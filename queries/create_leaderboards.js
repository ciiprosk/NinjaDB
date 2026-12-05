// ============================================================
// 05 - RICOSTRUZIONE DA ZERO DELLA COLLEZIONE leaderboards
// Database: Progetto_Clean
// Origine: speedrun (storico completo delle run verificate)
// Chiave della leaderboard: igdb_id + category_id
//
// MongoDB 7.x / mongosh
//
// Il file:
// 1. controlla che ogni run abbia game_id, igdb_id, category_id e tempo;
// 2. verifica la corrispondenza 1:1 game_id <-> igdb_id;
// 3. crea una leaderboard temporanea con le 10 run più veloci per coppia;
// 4. controlla il risultato e lo confronta con la vecchia leaderboard;
// 5. sostituisce leaderboards solo dopo i controlli.
// ============================================================

const databaseName = "Progetto_Clean";
const sourceCollectionName = "speedrun";
const gamesCollectionName = "gioco_merged";
const targetCollectionName = "leaderboards";
const TOP_N = 10;

const d = db.getSiblingDB(databaseName);
const collectionNames = d.getCollectionNames();

for (const requiredCollection of [sourceCollectionName, gamesCollectionName]) {
  if (!collectionNames.includes(requiredCollection)) {
    throw new Error(
      `Collezione '${requiredCollection}' non trovata nel database '${databaseName}'.`
    );
  }
}

const speedrun = d.getCollection(sourceCollectionName);
const sourceRunCount = speedrun.countDocuments({});

if (sourceRunCount === 0) {
  throw new Error(`La collezione '${sourceCollectionName}' è vuota.`);
}

// La leaderboard deve poter essere ricostruita interamente usando igdb_id.
// Se anche una sola run è priva di uno dei campi chiave, lo script si ferma
// invece di escluderla silenziosamente e produrre una leaderboard incompleta.
const invalidRunCountResult = speedrun.aggregate([
  {
    $match: {
      $expr: {
        $or: [
          { $ne: [{ $type: "$game_id" }, "string"] },
          { $eq: ["$game_id", ""] },
          { $not: [{ $isNumber: "$igdb_id" }] },
          { $ne: [{ $type: "$category_id" }, "string"] },
          { $eq: ["$category_id", ""] },
          { $not: [{ $isNumber: "$primary_time_s" }] },
          { $lte: ["$primary_time_s", 0] }
        ]
      }
    }
  },
  { $count: "invalidRuns" }
]).toArray();

const invalidRunCount = invalidRunCountResult.length > 0
  ? invalidRunCountResult[0].invalidRuns
  : 0;

if (invalidRunCount > 0) {
  throw new Error(
    `Trovate ${invalidRunCount} run senza game_id/igdb_id/category_id validi ` +
    `o con primary_time_s non numerico/positivo. Nessuna modifica applicata.`
  );
}

// Controllo 1: un game_id Speedrun.com non deve puntare a più igdb_id.
const gameIdToMultipleIgdb = speedrun.aggregate([
  {
    $group: {
      _id: "$game_id",
      igdbIds: { $addToSet: "$igdb_id" }
    }
  },
  {
    $match: {
      $expr: { $gt: [{ $size: "$igdbIds" }, 1] }
    }
  },
  { $limit: 1 }
]).toArray();

// Controllo 2: un igdb_id non deve raccogliere più game_id Speedrun.com.
const igdbToMultipleGameIds = speedrun.aggregate([
  {
    $group: {
      _id: "$igdb_id",
      gameIds: { $addToSet: "$game_id" }
    }
  },
  {
    $match: {
      $expr: { $gt: [{ $size: "$gameIds" }, 1] }
    }
  },
  { $limit: 1 }
]).toArray();

if (gameIdToMultipleIgdb.length > 0 || igdbToMultipleGameIds.length > 0) {
  print("Mapping non biunivoco: esempi di anomalie");
  printjson({
    gameIdToMultipleIgdb: gameIdToMultipleIgdb,
    igdbToMultipleGameIds: igdbToMultipleGameIds
  });
  throw new Error(
    "La relazione game_id <-> igdb_id non risulta 1:1. " +
    "La leaderboard esistente non è stata modificata."
  );
}

// Controllo referenziale: ogni igdb_id usato dalle run deve esistere come _id
// nella collezione canonica gioco_merged.
const orphanIgdbIds = speedrun.aggregate([
  { $group: { _id: "$igdb_id" } },
  {
    $lookup: {
      from: gamesCollectionName,
      localField: "_id",
      foreignField: "_id",
      as: "game"
    }
  },
  { $match: { $expr: { $eq: [{ $size: "$game" }, 0] } } },
  { $limit: 5 },
  { $project: { _id: 1 } }
]).toArray();

if (orphanIgdbIds.length > 0) {
  throw new Error(
    "Alcuni igdb_id delle run non esistono in gioco_merged. Esempi: " +
    `${tojson(orphanIgdbIds)}. Nessuna modifica applicata.`
  );
}

print(`Database: ${databaseName}`);
print(`Run in '${sourceCollectionName}': ${sourceRunCount}`);
print("Controlli preliminari superati: tutte le run sono mappate e la relazione è 1:1.");

// Nome temporaneo univoco: la leaderboard attuale resta intatta durante la build.
const timestamp = new Date().toISOString().replace(/[-:.TZ]/g, "");
const stagingCollectionName = `leaderboards_build_${timestamp}`;

if (collectionNames.includes(stagingCollectionName)) {
  throw new Error(`La collezione temporanea '${stagingCollectionName}' esiste già.`);
}

print(`Creo '${stagingCollectionName}'...`);

speedrun.aggregate([
  {
    $group: {
      _id: {
        igdb_id: "$igdb_id",
        category_id: "$category_id"
      },
      top_runs: {
        $topN: {
          n: TOP_N,
          sortBy: { primary_time_s: 1 },
          output: {
            run_id: "$_id",
            player_id: "$player_id",
            primary_time_s: "$primary_time_s",
            date: "$date",
            video_url: "$video_url"
          }
        }
      }
    }
  },
  {
    $project: {
      _id: 0,
      igdb_id: "$_id.igdb_id",
      category_id: "$_id.category_id",
      top_runs: 1
    }
  },
  { $out: stagingCollectionName }
], { allowDiskUse: true }).toArray();

const staging = d.getCollection(stagingCollectionName);
const stagingCount = staging.countDocuments({});

if (stagingCount === 0) {
  staging.drop();
  throw new Error("La pipeline non ha prodotto documenti; la leaderboard esistente è rimasta intatta.");
}

// Verifica che ogni documento contenga al massimo TOP_N risultati.
const stagingSummaryResult = staging.aggregate([
  {
    $project: {
      runCount: { $size: "$top_runs" }
    }
  },
  {
    $group: {
      _id: null,
      leaderboardDocuments: { $sum: 1 },
      embeddedRuns: { $sum: "$runCount" },
      maxRunsPerLeaderboard: { $max: "$runCount" },
      minRunsPerLeaderboard: { $min: "$runCount" }
    }
  }
]).toArray();

const stagingSummary = stagingSummaryResult[0];

if (stagingSummary.maxRunsPerLeaderboard > TOP_N) {
  staging.drop();
  throw new Error(`Trovata una leaderboard con più di ${TOP_N} run. Sostituzione annullata.`);
}

// Una sola leaderboard per ogni coppia IGDB/categoria.
staging.createIndex(
  { igdb_id: 1, category_id: 1 },
  { unique: true, name: "igdb_category_unique" }
);

// Se esiste già la vecchia leaderboard, il numero di coppie deve coincidere.
// Con mapping 1:1 e nessuna run esclusa, il conteggio deve restare invariato.
const oldLeaderboardExists = d.getCollectionNames().includes(targetCollectionName);
const oldLeaderboardCount = oldLeaderboardExists
  ? d.getCollection(targetCollectionName).countDocuments({})
  : null;

if (oldLeaderboardExists && oldLeaderboardCount !== stagingCount) {
  staging.drop();
  throw new Error(
    `Conteggio diverso dalla leaderboard precedente: vecchia=${oldLeaderboardCount}, ` +
    `nuova=${stagingCount}. La collezione '${targetCollectionName}' è rimasta intatta.`
  );
}

// Sostituzione finale: viene eseguita soltanto dopo tutti i controlli.
// dropTarget=true sostituisce la vecchia leaderboards, se presente.
const renameResult = staging.renameCollection(targetCollectionName, true);

if (!renameResult || renameResult.ok !== 1) {
  throw new Error(
    `Impossibile rinominare '${stagingCollectionName}' in '${targetCollectionName}'. ` +
    `Risposta: ${tojson(renameResult)}`
  );
}

const leaderboards = d.getCollection(targetCollectionName);
const finalCount = leaderboards.countDocuments({});
const missingLegacyFieldCount = leaderboards.countDocuments({ game_id: { $exists: true } });

if (finalCount !== stagingCount || missingLegacyFieldCount !== 0) {
  throw new Error(
    `Verifica finale non superata: documenti=${finalCount}/${stagingCount}, ` +
    `documenti con game_id residuo=${missingLegacyFieldCount}.`
  );
}

print("\nRicostruzione completata.");
printjson({
  database: databaseName,
  sourceCollection: sourceCollectionName,
  catalogCollection: gamesCollectionName,
  sourceRuns: sourceRunCount,
  oldLeaderboardDocuments: oldLeaderboardCount,
  newLeaderboardDocuments: finalCount,
  embeddedRuns: stagingSummary.embeddedRuns,
  minRunsPerLeaderboard: stagingSummary.minRunsPerLeaderboard,
  maxRunsPerLeaderboard: stagingSummary.maxRunsPerLeaderboard,
  groupingKey: ["igdb_id", "category_id"],
  sort: { primary_time_s: 1 },
  topN: TOP_N,
  uniqueIndex: "igdb_category_unique"
});

print("\nEsempio di documento prodotto:");
printjson(leaderboards.findOne({}, { _id: 1, igdb_id: 1, category_id: 1, top_runs: 1 }));
