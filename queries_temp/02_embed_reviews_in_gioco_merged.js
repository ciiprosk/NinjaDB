const databaseName = "ninjaDB";
const reviewsCollectionName = "recensioni";
const targetCollectionName = "gioco_merged";
const stagingPrefix = "reviews_igdb_build_";
const legacyStagingPrefix = "review_samples_igdb_build_";
const criticBuckets = ["critic_low", "critic_medium", "critic_high"];

const d = db.getSiblingDB(databaseName);
const collectionNames = d.getCollectionNames();

for (const name of [reviewsCollectionName, targetCollectionName]) {
  if (!collectionNames.includes(name)) {
    throw new Error(`Collezione '${name}' non trovata in '${databaseName}'.`);
  }
}

const [majorVersion] = d.version().split(".").map(Number);
if (majorVersion < 5) {
  throw new Error("Questo script richiede MongoDB 5.0 o successivo ($setWindowFields).");
}

const staleStagingCollections = collectionNames.filter(name =>
  name.startsWith(stagingPrefix) || name.startsWith(legacyStagingPrefix)
);
if (staleStagingCollections.length > 0) {
  throw new Error(
    `Trovate collezioni temporanee precedenti: ${staleStagingCollections.join(", ")}. ` +
    "Verificale prima di rilanciare lo script."
  );
}

const reviews = d.getCollection(reviewsCollectionName);
const target = d.getCollection(targetCollectionName);
const timestamp = new Date().toISOString().replace(/[-:.TZ]/g, "");
const mappingCollectionName = `${stagingPrefix}map_${timestamp}`;
const samplesCollectionName = `${stagingPrefix}samples_${timestamp}`;
const staleCollectionName = `${stagingPrefix}stale_${timestamp}`;

const eligibleReviewFilter = {
  "game.join_key": { $type: "string", $ne: "" },
  text: { $type: "string", $regex: /\S/ },
  $or: [
    {
      source: { $in: ["metacritic", "opencritic"] },
      source_type: "critic",
      "score.normalized_100": { $gte: 0, $lte: 100 }
    },
    {
      source: "steam",
      source_type: "user",
      voted_up: { $in: [true, false] }
    }
  ]
};

print("Creo una mappa temporanea da games_source_join_keys...");

target.aggregate([
  { $unwind: "$games_source_join_keys" },
  {
    $match: {
      games_source_join_keys: { $type: "string", $ne: "" }
    }
  },
  {
    $project: {
      _id: 0,
      source_join_key: "$games_source_join_keys",
      igdb_id: "$_id"
    }
  },
  { $out: mappingCollectionName }
], { allowDiskUse: true }).toArray();

const mapping = d.getCollection(mappingCollectionName);
const duplicateSourceKeys = mapping.aggregate([
  { $group: { _id: "$source_join_key", count: { $sum: 1 } } },
  { $match: { count: { $gt: 1 } } },
  { $limit: 1 }
]).toArray();

if (duplicateSourceKeys.length > 0) {
  throw new Error(
    `Una o più games_source_join_keys puntano a più ID IGDB. ` +
    `La mappa '${mappingCollectionName}' è stata conservata; merge interrotto.`
  );
}

mapping.createIndex(
  { source_join_key: 1 },
  { unique: true, name: "source_join_key_unique" }
);

const mappingSummary = reviews.aggregate([
  { $match: eligibleReviewFilter },
  {
    $group: {
      _id: "$game.join_key",
      reviewCount: { $sum: 1 }
    }
  },
  {
    $lookup: {
      from: mappingCollectionName,
      localField: "_id",
      foreignField: "source_join_key",
      as: "mapping"
    }
  },
  { $set: { mappingCount: { $size: "$mapping" } } },
  {
    $group: {
      _id: null,
      eligibleJoinKeys: { $sum: 1 },
      eligibleReviews: { $sum: "$reviewCount" },
      mappedJoinKeys: {
        $sum: { $cond: [{ $eq: ["$mappingCount", 1] }, 1, 0] }
      },
      mappedReviews: {
        $sum: {
          $cond: [{ $eq: ["$mappingCount", 1] }, "$reviewCount", 0]
        }
      },
      unmappedJoinKeys: {
        $sum: { $cond: [{ $eq: ["$mappingCount", 0] }, 1, 0] }
      },
      unmappedReviews: {
        $sum: {
          $cond: [{ $eq: ["$mappingCount", 0] }, "$reviewCount", 0]
        }
      },
      ambiguousJoinKeys: {
        $sum: { $cond: [{ $gt: ["$mappingCount", 1] }, 1, 0] }
      }
    }
  }
], { allowDiskUse: true }).toArray()[0] || {
  eligibleJoinKeys: 0,
  eligibleReviews: 0,
  mappedJoinKeys: 0,
  mappedReviews: 0,
  unmappedJoinKeys: 0,
  unmappedReviews: 0,
  ambiguousJoinKeys: 0
};

print("Copertura mapping recensioni -> ID IGDB:");
printjson(mappingSummary);

if (mappingSummary.ambiguousJoinKeys > 0) {
  throw new Error(
    `${mappingSummary.ambiguousJoinKeys} chiavi recensione hanno mapping ambiguo. ` +
    `La mappa '${mappingCollectionName}' è stata conservata; merge interrotto.`
  );
}

print(`Costruisco il campione temporaneo '${samplesCollectionName}'...`);

reviews.aggregate([
  { $match: eligibleReviewFilter },
  {
    $lookup: {
      from: mappingCollectionName,
      localField: "game.join_key",
      foreignField: "source_join_key",
      as: "_review_game"
    }
  },
  { $unwind: "$_review_game" },
  {
    $set: {
      _sample_game_id: "$_review_game.igdb_id",
      _sample_bucket: {
        $switch: {
          branches: [
            {
              case: { $eq: ["$source", "steam"] },
              then: {
                $cond: [
                  "$voted_up",
                  "steam_positive",
                  "steam_negative"
                ]
              }
            },
            {
              case: { $lt: ["$score.normalized_100", 60] },
              then: "critic_low"
            },
            {
              case: { $lt: ["$score.normalized_100", 80] },
              then: "critic_medium"
            }
          ],
          default: "critic_high"
        }
      }
    }
  },
  {
    $setWindowFields: {
      partitionBy: {
        igdb_id: "$_sample_game_id",
        bucket: "$_sample_bucket"
      },
      sortBy: { _id: 1 },
      output: { _sample_rank: { $documentNumber: {} } }
    }
  },
  {
    $match: {
      $expr: {
        $lte: [
          "$_sample_rank",
          {
            $cond: [
              { $in: ["$_sample_bucket", criticBuckets] },
              2,
              3
            ]
          }
        ]
      }
    }
  },
  {
    $set: {
      _sample_order: {
        $switch: {
          branches: [
            { case: { $eq: ["$_sample_bucket", "critic_low"] }, then: 1 },
            { case: { $eq: ["$_sample_bucket", "critic_medium"] }, then: 2 },
            { case: { $eq: ["$_sample_bucket", "critic_high"] }, then: 3 },
            { case: { $eq: ["$_sample_bucket", "steam_negative"] }, then: 4 }
          ],
          default: 5
        }
      }
    }
  },
  { $sort: { _sample_game_id: 1, _sample_order: 1, _id: 1 } },
  {
    $group: {
      _id: "$_sample_game_id",
      samples: {
        $push: {
          bucket: "$_sample_bucket",
          review_id: "$_id",
          source: "$source",
          source_type: "$source_type",
          score: "$score",
          date: "$date",
          text: "$text",
          voted_up: "$voted_up"
        }
      }
    }
  },
  {
    $set: {
      reviews: {
        critic_reviews: {
          $map: {
            input: {
              $filter: {
                input: "$samples",
                as: "sample",
                cond: { $in: ["$$sample.bucket", criticBuckets] }
              }
            },
            as: "sample",
            in: {
              review_id: "$$sample.review_id",
              bucket: "$$sample.bucket",
              source: "$$sample.source",
              source_type: "$$sample.source_type",
              score: "$$sample.score",
              date: "$$sample.date",
              text: "$$sample.text"
            }
          }
        },
        steam_users: {
          $map: {
            input: {
              $filter: {
                input: "$samples",
                as: "sample",
                cond: {
                  $in: [
                    "$$sample.bucket",
                    ["steam_negative", "steam_positive"]
                  ]
                }
              }
            },
            as: "sample",
            in: {
              review_id: "$$sample.review_id",
              bucket: "$$sample.bucket",
              source: "$$sample.source",
              source_type: "$$sample.source_type",
              date: "$$sample.date",
              text: "$$sample.text",
              voted_up: "$$sample.voted_up"
            }
          }
        }
      }
    }
  },
  { $project: { _id: 1, reviews: 1 } },
  { $out: samplesCollectionName }
], { allowDiskUse: true }).toArray();

const samples = d.getCollection(samplesCollectionName);
const stagedGameCount = samples.countDocuments({});

if (stagedGameCount === 0) {
  throw new Error(
    `Nessun campione prodotto. La staging '${samplesCollectionName}' ` +
    "è stata conservata; gioco_merged non è stata modificata."
  );
}

const missingTargets = samples.aggregate([
  {
    $lookup: {
      from: targetCollectionName,
      localField: "_id",
      foreignField: "_id",
      as: "_target"
    }
  },
  { $match: { $expr: { $ne: [{ $size: "$_target" }, 1] } } },
  { $limit: 1 }
]).toArray();

if (missingTargets.length > 0) {
  throw new Error(
    `Un ID IGDB campionato non esiste in '${targetCollectionName}'. ` +
    `La staging '${samplesCollectionName}' è stata conservata; merge interrotto.`
  );
}

const sampleSummary = samples.aggregate([
  {
    $project: {
      criticCount: { $size: "$reviews.critic_reviews" },
      steamCount: { $size: "$reviews.steam_users" },
      criticLowCount: {
        $size: {
          $filter: {
            input: "$reviews.critic_reviews",
            as: "review",
            cond: { $lt: ["$$review.score.normalized_100", 60] }
          }
        }
      },
      criticMediumCount: {
        $size: {
          $filter: {
            input: "$reviews.critic_reviews",
            as: "review",
            cond: {
              $and: [
                { $gte: ["$$review.score.normalized_100", 60] },
                { $lt: ["$$review.score.normalized_100", 80] }
              ]
            }
          }
        }
      },
      criticHighCount: {
        $size: {
          $filter: {
            input: "$reviews.critic_reviews",
            as: "review",
            cond: { $gte: ["$$review.score.normalized_100", 80] }
          }
        }
      },
      steamPositiveCount: {
        $size: {
          $filter: {
            input: "$reviews.steam_users",
            as: "review",
            cond: { $eq: ["$$review.voted_up", true] }
          }
        }
      },
      steamNegativeCount: {
        $size: {
          $filter: {
            input: "$reviews.steam_users",
            as: "review",
            cond: { $eq: ["$$review.voted_up", false] }
          }
        }
      }
    }
  },
  {
    $group: {
      _id: null,
      games: { $sum: 1 },
      criticReviews: { $sum: "$criticCount" },
      steamReviews: { $sum: "$steamCount" },
      maxCriticReviews: { $max: "$criticCount" },
      maxSteamReviews: { $max: "$steamCount" },
      maxCriticLow: { $max: "$criticLowCount" },
      maxCriticMedium: { $max: "$criticMediumCount" },
      maxCriticHigh: { $max: "$criticHighCount" },
      maxSteamPositive: { $max: "$steamPositiveCount" },
      maxSteamNegative: { $max: "$steamNegativeCount" },
      maxReviewsPerGame: {
        $max: { $add: ["$criticCount", "$steamCount"] }
      }
    }
  }
]).toArray()[0];

if (
  sampleSummary.maxCriticReviews > 6 ||
  sampleSummary.maxSteamReviews > 6 ||
  sampleSummary.maxCriticLow > 2 ||
  sampleSummary.maxCriticMedium > 2 ||
  sampleSummary.maxCriticHigh > 2 ||
  sampleSummary.maxSteamPositive > 3 ||
  sampleSummary.maxSteamNegative > 3 ||
  sampleSummary.maxReviewsPerGame > 12
) {
  throw new Error(
    `Limiti del campione non rispettati: ${tojson(sampleSummary)}. ` +
    `La staging '${samplesCollectionName}' è stata conservata; merge interrotto.`
  );
}

const staleSamples = target.aggregate([
  {
    $match: {
      $or: [
        { reviews: { $exists: true } },
        { review_samples: { $exists: true } }
      ]
    }
  },
  {
    $lookup: {
      from: samplesCollectionName,
      localField: "_id",
      foreignField: "_id",
      as: "_new_samples"
    }
  },
  { $match: { $expr: { $eq: [{ $size: "$_new_samples" }, 0] } } },
  { $project: { _id: 1 } },
  { $out: staleCollectionName }
], { allowDiskUse: true }).toArray();

const staleSampleCount = d.getCollection(staleCollectionName).countDocuments({});
const legacyReviewSampleCount = target.countDocuments({
  review_samples: { $exists: true }
});
print(`Campione validato per ${stagedGameCount} ID IGDB; campi obsoleti da rimuovere: ${staleSampleCount}.`);

samples.aggregate([
  {
    $merge: {
      into: targetCollectionName,
      on: "_id",
      whenMatched: [
        { $set: { reviews: "$$new.reviews" } },
        { $unset: "review_samples" }
      ],
      whenNotMatched: "fail"
    }
  }
], { allowDiskUse: true }).toArray();

if (staleSampleCount > 0) {
  d.getCollection(staleCollectionName).aggregate([
    {
      $merge: {
        into: targetCollectionName,
        on: "_id",
        whenMatched: [{ $unset: ["reviews", "review_samples"] }],
        whenNotMatched: "discard"
      }
    }
  ]).toArray();
}

const populatedTargetCount = target.countDocuments({
  reviews: { $exists: true }
});
const legacyFieldCount = target.countDocuments({
  review_samples: { $exists: true }
});

if (populatedTargetCount !== stagedGameCount || legacyFieldCount !== 0) {
  throw new Error(
    `Verifica finale fallita: attesi ${stagedGameCount} documenti con campione, ` +
    `trovati ${populatedTargetCount}; campi review_samples residui: ` +
    `${legacyFieldCount}. Le staging sono state conservate.`
  );
}

printjson({
  database: databaseName,
  reviews: reviewsCollectionName,
  target: targetCollectionName,
  finalField: "reviews",
  previousReviewSampleFieldRemovedFrom: legacyReviewSampleCount,
  eligibleReviewJoinKeys: mappingSummary.eligibleJoinKeys,
  mappedReviewJoinKeys: mappingSummary.mappedJoinKeys,
  unmappedReviewJoinKeys: mappingSummary.unmappedJoinKeys,
  unmappedReviewDocuments: mappingSummary.unmappedReviews,
  gamesWithSamples: sampleSummary.games,
  criticReviews: sampleSummary.criticReviews,
  steamReviews: sampleSummary.steamReviews,
  maxCriticReviewsPerIgdbId: sampleSummary.maxCriticReviews,
  maxSteamReviewsPerIgdbId: sampleSummary.maxSteamReviews,
  maxCriticsPerBand: Math.max(
    sampleSummary.maxCriticLow,
    sampleSummary.maxCriticMedium,
    sampleSummary.maxCriticHigh
  ),
  maxSteamPerPolarity: Math.max(
    sampleSummary.maxSteamPositive,
    sampleSummary.maxSteamNegative
  ),
  maxReviewsPerIgdbId: sampleSummary.maxReviewsPerGame,
  staleSamplesRemoved: staleSampleCount
});

for (const name of [
  mappingCollectionName,
  samplesCollectionName,
  staleCollectionName
]) {
  if (!d.getCollection(name).drop()) {
    throw new Error(`Non è stato possibile rimuovere la staging '${name}'.`);
  }
}

print("Merge ibrido delle recensioni completato.");
