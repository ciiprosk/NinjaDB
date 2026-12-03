(() => {
  const databaseName = "ninjaDB";
  const gamesCollectionName = "games";
  const igdbCollectionName = "giochi";
  const targetCollectionName = "gioco_merged";
  const stagingPrefix = "gioco_merged_build_";
  const backupPrefix = "gioco_merged_backup_";

  const d = db.getSiblingDB(databaseName);
  const collectionNames = d.getCollectionNames();

  for (const name of [gamesCollectionName, igdbCollectionName]) {
    if (!collectionNames.includes(name)) {
      throw new Error(`Collezione '${name}' non trovata in '${databaseName}'.`);
    }
  }

  const staleStagingCollections = collectionNames.filter(name =>
    name.startsWith(stagingPrefix)
  );
  if (staleStagingCollections.length > 0) {
    throw new Error(
      `Trovate collezioni temporanee precedenti: ${staleStagingCollections.join(", ")}. ` +
      "Verificale prima di rilanciare lo script."
    );
  }

  const games = d.getCollection(gamesCollectionName);
  const igdb = d.getCollection(igdbCollectionName);

  const invalidGames = games.countDocuments({
    $or: [
      { _id: { $not: { $type: "string" } } },
      { join_key: { $not: { $type: "string" } } },
      { join_key: "" }
    ]
  });
  if (invalidGames > 0) {
    throw new Error(
      `${invalidGames} documenti in '${gamesCollectionName}' non hanno ` +
      "_id e join_key testuali e validi."
    );
  }

  const mismatchedJoinKeys = games.countDocuments({
    $expr: { $ne: ["$_id", "$join_key"] }
  });
  if (mismatchedJoinKeys > 0) {
    throw new Error(
      `${mismatchedJoinKeys} documenti hanno _id diverso da join_key; ` +
      "serve verificare le chiavi prima del merge."
    );
  }

  const invalidIgdbRecords = igdb.countDocuments({
    $or: [
      { id: { $not: { $type: "number" } } },
      { name: { $not: { $type: "string" } } }
    ]
  });
  if (invalidIgdbRecords > 0) {
    throw new Error(
      `${invalidIgdbRecords} documenti in '${igdbCollectionName}' non hanno ` +
      "id numerico e name testuale."
    );
  }

  const duplicateIgdbIds = igdb.aggregate([
    { $group: { _id: "$id", count: { $sum: 1 } } },
    { $match: { count: { $gt: 1 } } },
    { $limit: 1 }
  ], { allowDiskUse: true }).toArray();
  if (duplicateIgdbIds.length > 0) {
    throw new Error(
      `La collezione '${igdbCollectionName}' contiene id IGDB duplicati.`
    );
  }

  games.createIndex({ igdb_id: 1 });
  igdb.createIndex({ id: 1 });

  const gamesWithoutIgdbId = games.countDocuments({
    $or: [
      { igdb_id: { $exists: false } },
      { igdb_id: null }
    ]
  });
  const gamesWithInvalidIgdbId = games.countDocuments({
    $and: [
      { igdb_id: { $exists: true, $ne: null } },
      { igdb_id: { $not: { $type: "number" } } }
    ]
  });
  const gamesWithUnmatchedIgdb = games.aggregate([
    { $match: { igdb_id: { $type: "number" } } },
    {
      $lookup: {
        from: igdbCollectionName,
        localField: "igdb_id",
        foreignField: "id",
        as: "_igdb_match"
      }
    },
    { $match: { $expr: { $eq: [{ $size: "$_igdb_match" }, 0] } } },
    { $count: "count" }
  ], { allowDiskUse: true }).toArray();
  const gamesWithUnmatchedIgdbCount = gamesWithUnmatchedIgdb.length
    ? gamesWithUnmatchedIgdb[0].count
    : 0;
  const gamesDuplicateIgdbSummary = games.aggregate([
    { $match: { igdb_id: { $type: "number" } } },
    { $group: { _id: "$igdb_id", rows: { $sum: 1 } } },
    { $match: { rows: { $gt: 1 } } },
    {
      $group: {
        _id: null,
        idsWithMultipleRows: { $sum: 1 },
        extraRows: { $sum: { $subtract: ["$rows", 1] } }
      }
    }
  ], { allowDiskUse: true }).toArray()[0] || {
    idsWithMultipleRows: 0,
    extraRows: 0
  };

  function nonEmptyMetricObject(objectExpression) {
    return {
      $arrayToObject: {
        $filter: {
          input: {
            $objectToArray: {
              $cond: [
                { $eq: [{ $type: objectExpression }, "object"] },
                objectExpression,
                {}
              ]
            }
          },
          as: "field",
          cond: {
            $and: [
              { $ne: ["$$field.v", null] },
              { $ne: ["$$field.v", ""] },
              {
                $cond: [
                  { $isArray: "$$field.v" },
                  { $gt: [{ $size: "$$field.v" }, 0] },
                  {
                    $cond: [
                      { $eq: [{ $type: "$$field.v" }, "object"] },
                      {
                        $gt: [
                          { $size: { $objectToArray: "$$field.v" } },
                          0
                        ]
                      },
                      true
                    ]
                  }
                ]
              }
            ]
          }
        }
      }
    };
  }

  function metricFieldCount(objectExpression) {
    return {
      $size: {
        $objectToArray: nonEmptyMetricObject(objectExpression)
      }
    };
  }

  function gameMetricCompletenessScore() {
    return {
      $add: [
        metricFieldCount("$hltb"),
        metricFieldCount("$metacritic"),
        metricFieldCount("$steam"),
        metricFieldCount("$opencritic")
      ]
    };
  }

  const expectedOutputCount = igdb.countDocuments({});
  if (expectedOutputCount === 0) {
    throw new Error("Non sono stati trovati record IGDB da trasformare.");
  }

  const stagingCollectionName =
    `${stagingPrefix}${new Date().toISOString().replace(/[-:.TZ]/g, "")}`;

  print(
    `Creo la staging per ${expectedOutputCount} ID IGDB, un documento per ID...`
  );

  igdb.aggregate([
    {
      $lookup: {
        from: gamesCollectionName,
        let: { sourceIgdbId: "$id" },
        pipeline: [
          { $match: { $expr: { $eq: ["$igdb_id", "$$sourceIgdbId"] } } },
          { $set: { _metric_completeness_score: gameMetricCompletenessScore() } },
          {
            $sort: {
              _metric_completeness_score: 1,
              join_key: -1,
              _id: -1
            }
          },
          {
            $group: {
              _id: null,
              source_join_keys: { $push: "$join_key" },
              source_count: { $sum: 1 },
              best_join_key: { $last: "$join_key" },
              hltb: { $mergeObjects: nonEmptyMetricObject("$hltb") },
              metacritic: { $mergeObjects: nonEmptyMetricObject("$metacritic") },
              steam: { $mergeObjects: nonEmptyMetricObject("$steam") },
              opencritic: { $mergeObjects: nonEmptyMetricObject("$opencritic") }
            }
          }
        ],
        as: "_games_source"
      }
    },
    {
      $set: {
        _games_source: {
          $ifNull: [
            { $arrayElemAt: ["$_games_source", 0] },
            {
              source_join_keys: [],
              source_count: 0,
              hltb: {},
              metacritic: {},
              steam: {},
              opencritic: {}
            }
          ]
        }
      }
    },
    {
      $project: {
        _id: "$id",
        join_key: {
          $cond: [
            {
              $and: [
                { $eq: [{ $type: "$join_key" }, "string"] },
                { $ne: ["$join_key", ""] }
              ]
            },
            "$join_key",
            "$_games_source.best_join_key"
          ]
        },
        igdb: {
          name: "$name",
          first_release_date: { $ifNull: ["$first_release_date", null] },
          genres: { $ifNull: ["$genres", []] },
          platforms: { $ifNull: ["$platforms", []] },
          themes: { $ifNull: ["$themes", []] },
          collections: { $ifNull: ["$collections", []] },
          franchises: { $ifNull: ["$franchises", []] },
          developers: { $ifNull: ["$developers", []] }
        },
        hltb: "$_games_source.hltb",
        metacritic: "$_games_source.metacritic",
        steam: "$_games_source.steam",
        opencritic: "$_games_source.opencritic",
        games_source_join_keys: "$_games_source.source_join_keys"
      }
    },
    { $out: stagingCollectionName }
  ], { allowDiskUse: true }).toArray();

  const staging = d.getCollection(stagingCollectionName);
  const stagingCount = staging.countDocuments({});
  if (stagingCount !== expectedOutputCount) {
    throw new Error(
      `Conteggio staging non corretto: attesi ${expectedOutputCount}, ` +
      `trovati ${stagingCount}. La staging '${stagingCollectionName}' ` +
      "è stata conservata; le collezioni sorgente non sono state modificate."
    );
  }

  staging.createIndex({ join_key: 1 }, { name: "igdb_join_key" });
  staging.createIndex(
    { games_source_join_keys: 1 },
    { name: "games_source_join_keys" }
  );

  const timestamp = new Date().toISOString().replace(/[-:.TZ]/g, "");
  const targetExists = d.getCollectionNames().includes(targetCollectionName);
  const backupCollectionName = `${backupPrefix}${timestamp}`;

  if (d.getCollectionNames().includes(backupCollectionName)) {
    throw new Error(
      `La collezione di backup '${backupCollectionName}' esiste già; ` +
      "non procedo con la rinomina."
    );
  }

  const admin = d.getSiblingDB("admin");
  let backupCreated = null;

  if (targetExists) {
    const backupResult = admin.runCommand({
      renameCollection: `${databaseName}.${targetCollectionName}`,
      to: `${databaseName}.${backupCollectionName}`,
      dropTarget: false
    });

    if (backupResult.ok !== 1) {
      throw new Error(
        `Backup della vecchia collezione fallito: ${tojson(backupResult)}`
      );
    }
    backupCreated = backupCollectionName;
  }

  const renameResult = admin.runCommand({
    renameCollection: `${databaseName}.${stagingCollectionName}`,
    to: `${databaseName}.${targetCollectionName}`,
    dropTarget: false
  });

  if (renameResult.ok !== 1) {
    throw new Error(
      `Rinomina della staging fallita: ${tojson(renameResult)}. ` +
      `La staging '${stagingCollectionName}' è stata conservata` +
      (backupCreated ? `; il backup è '${backupCreated}'.` : ".")
    );
  }

  const target = d.getCollection(targetCollectionName);
  const summary = {
    database: databaseName,
    target: targetCollectionName,
    documents: target.countDocuments({}),
    igdbRecordsWithoutGames: target.countDocuments({
      games_source_join_keys: { $size: 0 }
    }),
    gamesWithoutIgdbId,
    gamesWithInvalidIgdbId,
    gamesWithUnmatchedIgdbId: gamesWithUnmatchedIgdbCount,
    gamesIdsWithMultipleRows: gamesDuplicateIgdbSummary.idsWithMultipleRows,
    extraGamesRowsMerged: gamesDuplicateIgdbSummary.extraRows,
    documentsWithoutHltb: target.countDocuments({ hltb: {} }),
    documentsWithoutMetacritic: target.countDocuments({ metacritic: {} }),
    documentsWithoutSteam: target.countDocuments({ steam: {} }),
    documentsWithoutOpencritic: target.countDocuments({ opencritic: {} }),
    oldCollectionBackup: backupCreated
  };
  printjson(summary);

  print("Esempi dei documenti creati:");
  printjson(target.find(
    { "igdb.name": /Marvel's Spider-Man/i },
    {
      _id: 1,
      join_key: 1,
      igdb: 1,
      hltb: 1,
      metacritic: 1,
      steam: 1,
      opencritic: 1,
      games_source_join_keys: 1
    }
  ).sort({ _id: 1 }).limit(5).toArray());

  print(
    `Completato: '${targetCollectionName}' contiene un documento per ID IGDB. ` +
    "I dati metrici delle righe games con lo stesso ID sono stati unificati."
  );
})();
