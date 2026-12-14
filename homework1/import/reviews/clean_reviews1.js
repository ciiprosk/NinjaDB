(() => {
  const databaseName = "ninjaDB";
  const collectionName = "reviews";
  const APPLY_CHANGES = false; // Imposta a true solo dopo aver verificato il report

  const d = db.getSiblingDB(databaseName);
  if (!d.getCollectionNames().includes(collectionName)) {
    throw new Error(`Collezione '${collectionName}' non trovata in '${databaseName}'.`);
  }

  const reviews = d.getCollection(collectionName);

  // Criteri di record non validi da eliminare
  const invalidReviewFilter = {
    $or: [
      { source: { $exists: false } }, // schede gioco o anagrafiche testate senza 'source'
      { source: { $nin: ["steam", "metacritic", "opencritic"] } },
      { source_type: { $nin: ["user", "critic", "unknown"] } },
      { "game.join_key": { $not: { $type: "string" } } },
      { "game.join_key": "" },
      { "game.igdb_id": { $not: { $type: "int" } } },
      { text: { $not: { $type: "string" } } },
      { text: { $regex: /^\s*$/ } } // testo nullo, vuoto o solo spazi bianchi
    ]
  };

  // Campi ridondanti o duplicati da rimuovere sui documenti validi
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

  const totalInitial = reviews.countDocuments({});
  const toDeleteCount = reviews.countDocuments(invalidReviewFilter);

  const preview = reviews.aggregate([
    { $match: { $nor: [invalidReviewFilter] } },
    {
      $group: {
        _id: null,
        validDocuments: { $sum: 1 },
        nullPlaytimeFields: {
          $sum: { $cond: [{ $eq: [{ $type: "$playtime_forever_hours" }, "null"] }, 1, 0] }
        },
        nullSteamAppIds: {
          $sum: { $cond: [{ $eq: [{ $type: "$game.steam_appid" }, "null"] }, 1, 0] }
        },
        steamAppIdMatchStatuses: {
          $sum: { $cond: [{ $ne: [{ $type: "$game.steam_appid_match_status" }, "missing"] }, 1, 0] }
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
        gameGenreArrays: {
          $sum: { $cond: [{ $eq: [{ $type: "$game.genres" }, "array"] }, 1, 0] }
        }
      }
    }
  ], { allowDiskUse: true }).toArray()[0] || {
    validDocuments: 0,
    nullPlaytimeFields: 0,
    nullSteamAppIds: 0,
    steamAppIdMatchStatuses: 0,
    redundantSourceOriginalFields: 0,
    redundantScoreKindFields: 0,
    duplicatedSteamRawScores: 0,
    gameGenreArrays: 0
  };

  print("=== ANTEPRIMA PULIZIA REVIEWS ===");
  printjson({
    totalInitial,
    documentsToDelete: toDeleteCount,
    remainingValidDocuments: preview.validDocuments,
    nullPlaytimeFieldsToRemove: preview.nullPlaytimeFields,
    nullSteamAppIdsToRemove: preview.nullSteamAppIds,
    steamAppIdMatchStatusesToRemove: preview.steamAppIdMatchStatuses,
    redundantSourceOriginalFields: preview.redundantSourceOriginalFields,
    redundantScoreKindFields: preview.redundantScoreKindFields,
    duplicatedSteamRawScores: preview.duplicatedSteamRawScores,
    gameGenreArraysPresent: preview.gameGenreArrays
  });

  if (!APPLY_CHANGES) {
    print("Dry-run attivo (APPLY_CHANGES = false): nessuna modifica applicata.");
    return;
  }

  const deleteResult = reviews.deleteMany(invalidReviewFilter);

  const updateResult = reviews.updateMany({}, [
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

  print("=== PULIZIA COMPLETATA ===");
  printjson({
    deletedDocuments: deleteResult.deletedCount,
    matchedDocuments: updateResult.matchedCount,
    modifiedDocuments: updateResult.modifiedCount,
    finalDocumentCount: reviews.countDocuments({})
  });
})();
