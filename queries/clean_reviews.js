const databaseName = "ninjaDB";
const collectionName = "recensioni";
const APPLY_CHANGES = false;

const d = db.getSiblingDB(databaseName);
if (!d.getCollectionNames().includes(collectionName)) {
  throw new Error(`Collezione '${collectionName}' non trovata in '${databaseName}'.`);
}

const reviews = d.getCollection(collectionName);
const reviewFilter = {
  source: { $in: ["steam", "metacritic", "opencritic"] },
  source_type: { $in: ["user", "critic", "unknown"] },
  "game.join_key": { $type: "string" }
};

const redundantSourceOriginal = {
  $or: [
    {
      $and: [
        { $in: ["$source_original", ["metacritic_user", "metacritic_users"]] },
        { $eq: ["$source", "metacritic"] },
        { $eq: ["$source_type", "user"] }
      ]
    },
    {
      $and: [
        { $eq: ["$source_original", "metacritic_critic"] },
        { $eq: ["$source", "metacritic"] },
        { $eq: ["$source_type", "critic"] }
      ]
    },
    {
      $and: [
        { $eq: ["$source_original", "opencritic"] },
        { $eq: ["$source", "opencritic"] },
        { $eq: ["$source_type", "critic"] }
      ]
    },
    {
      $and: [
        { $eq: ["$source_original", "steam"] },
        { $eq: ["$source", "steam"] },
        { $eq: ["$source_type", "user"] }
      ]
    }
  ]
};

const redundantScoreKind = {
  $or: [
    {
      $and: [
        { $eq: ["$source", "steam"] },
        { $eq: ["$source_type", "user"] },
        { $eq: ["$score.kind", "recommendation"] }
      ]
    },
    {
      $and: [
        { $in: ["$source", ["metacritic", "opencritic"]] },
        { $in: ["$source_type", ["user", "critic"]] },
        { $eq: ["$score.kind", "numeric"] }
      ]
    }
  ]
};

const duplicatedSteamRawScore = {
  $and: [
    { $eq: ["$source", "steam"] },
    { $eq: [{ $type: "$score.raw" }, "bool"] },
    { $eq: [{ $type: "$voted_up" }, "bool"] },
    { $eq: ["$score.raw", "$voted_up"] }
  ]
};

const summary = reviews.aggregate([
  { $match: reviewFilter },
  {
    $group: {
      _id: null,
      reviewDocuments: { $sum: 1 },
      nullPlaytimeFields: {
        $sum: {
          $cond: [
            { $eq: [{ $type: "$playtime_forever_hours" }, "null"] },
            1,
            0
          ]
        }
      },
      gameGenreArrays: {
        $sum: {
          $cond: [{ $eq: [{ $type: "$game.genres" }, "array"] }, 1, 0]
        }
      },
      nullSteamAppIds: {
        $sum: {
          $cond: [{ $eq: [{ $type: "$game.steam_appid" }, "null"] }, 1, 0]
        }
      },
      valuedSteamAppIds: {
        $sum: {
          $cond: [
            {
              $and: [
                { $ne: [{ $type: "$game.steam_appid" }, "missing"] },
                { $ne: [{ $type: "$game.steam_appid" }, "null"] }
              ]
            },
            1,
            0
          ]
        }
      },
      steamAppIdMatchStatuses: {
        $sum: {
          $cond: [
            { $ne: [{ $type: "$game.steam_appid_match_status" }, "missing"] },
            1,
            0
          ]
        }
      },
      redundantSourceOriginalFields: {
        $sum: { $cond: [redundantSourceOriginal, 1, 0] }
      },
      redundantScoreKindFields: {
        $sum: { $cond: [redundantScoreKind, 1, 0] }
      },
      duplicatedSteamRawScores: {
        $sum: { $cond: [duplicatedSteamRawScore, 1, 0] }
      },
      withJoinKey: {
        $sum: {
          $cond: [{ $eq: [{ $type: "$game.join_key" }, "string"] }, 1, 0]
        }
      },
      withIgdbId: {
        $sum: {
          $cond: [{ $ne: [{ $type: "$game.igdb_id" }, "missing"] }, 1, 0]
        }
      },
      withGameType: {
        $sum: {
          $cond: [{ $eq: [{ $type: "$game.game_type" }, "array"] }, 1, 0]
        }
      }
    }
  }
]).toArray()[0];

if (!summary) {
  throw new Error("Nessuna recensione trovata con le fonti attese.");
}

const genreCheck = reviews.aggregate([
  {
    $match: {
      ...reviewFilter,
      "game.genres": { $type: "array" }
    }
  },
  {
    $group: {
      _id: "$game.join_key",
      genres: { $first: "$game.genres" },
      igdbId: { $first: "$game.igdb_id" }
    }
  },
  {
    $lookup: {
      from: "games",
      localField: "_id",
      foreignField: "_id",
      as: "catalogGames"
    }
  },
  {
    $lookup: {
      from: "giochi",
      localField: "igdbId",
      foreignField: "id",
      as: "igdbGames"
    }
  },
  {
    $set: {
      gameCount: { $size: "$catalogGames" },
      igdbCount: { $size: "$igdbGames" },
      catalogGenres: { $arrayElemAt: ["$catalogGames.genres", 0] },
      igdbGenres: { $arrayElemAt: ["$igdbGames.genres", 0] }
    }
  },
  {
    $group: {
      _id: null,
      distinctKeysWithGenres: { $sum: 1 },
      unrecoverableKeys: {
        $sum: {
          $cond: [
            {
              $and: [
                {
                  $not: [
                    {
                      $and: [
                        { $eq: ["$gameCount", 1] },
                        { $eq: ["$genres", "$catalogGenres"] }
                      ]
                    }
                  ]
                },
                {
                  $not: [
                    {
                      $and: [
                        { $eq: ["$igdbCount", 1] },
                        { $eq: ["$genres", "$igdbGenres"] }
                      ]
                    }
                  ]
                }
              ]
            },
            1,
            0
          ]
        }
      }
    }
  }
], { allowDiskUse: true }).toArray()[0] || {
  distinctKeysWithGenres: 0,
  unrecoverableKeys: 0
};

print("Anteprima pulizia recensioni:");
printjson(summary);
print("Verifica recuperabilità dei generi via games.join_key o game.igdb_id:");
printjson(genreCheck);
print("Da preservare: game.join_key, game.igdb_id, game.game_type e game.game_type_match_status.");
print("Un game.game_type vuoto/mancante non viene convertito in 'non-indie'.");

if (genreCheck.unrecoverableKeys > 0) {
  throw new Error(
    `${genreCheck.unrecoverableKeys} chiavi hanno generi non recuperabili; ` +
    "nessun campo è stato modificato."
  );
}

if (!APPLY_CHANGES) {
  print("Nessuna modifica applicata. Imposta APPLY_CHANGES = true dopo aver verificato l'anteprima.");
} else {
  const result = reviews.updateMany(reviewFilter, [
    {
      $set: {
        playtime_forever_hours: {
          $cond: [
            { $eq: [{ $type: "$playtime_forever_hours" }, "null"] },
            "$$REMOVE",
            "$playtime_forever_hours"
          ]
        },
        source_original: {
          $cond: [redundantSourceOriginal, "$$REMOVE", "$source_original"]
        },
        "score.kind": {
          $cond: [redundantScoreKind, "$$REMOVE", "$score.kind"]
        },
        "score.raw": {
          $cond: [duplicatedSteamRawScore, "$$REMOVE", "$score.raw"]
        },
        "game.genres": "$$REMOVE",
        "game.steam_appid": {
          $cond: [
            { $eq: [{ $type: "$game.steam_appid" }, "null"] },
            "$$REMOVE",
            "$game.steam_appid"
          ]
        },
        "game.steam_appid_match_status": "$$REMOVE"
      }
    }
  ]);

  printjson({
    matchedDocuments: result.matchedCount,
    modifiedDocuments: result.modifiedCount
  });
}
