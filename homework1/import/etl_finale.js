const adminDb = db.getSiblingDB("admin");
const d = db.getSiblingDB("ninjaDB");

print("1. Creazione collezione derivata leaderboards...");
d.speedrun_enriched.aggregate([
  {
    $match: {
      igdb_id: { $type: "number" },
      category_id: { $type: "string", $ne: "" },
      primary_time_s: { $type: "number", $gte: 0 }
    }
  },
  { $sort: { igdb_id: 1, category_id: 1, primary_time_s: 1 } },
  {
    $group: {
      _id: { igdb_id: "$igdb_id", category_id: "$category_id" },
      game_id: { $first: "$game_id" },
      category_name: { $first: "$category_name" },
      total_runs: { $sum: 1 },
      top_runs: {
        $push: {
          run_id: "$_id",
          player_id: "$player_id",
          primary_time_s: "$primary_time_s",
          date: "$date",
          video_url: "$video_url",
          platform_id: "$platform_id",
          emulated: "$emulated"
        }
      }
    }
  },
  {
    $project: {
      _id: { $concat: [{ $toString: "$_id.igdb_id" }, ":", "$_id.category_id"] },
      igdb_id: "$_id.igdb_id",
      game_id: 1,
      category_id: "$_id.category_id",
      category_name: 1,
      total_runs: 1,
      top_runs: { $slice: ["$top_runs", 10] }
    }
  },
  { $out: "leaderboards" }
], { allowDiskUse: true }).toArray();

print("2. Archiviazione collezioni ETL/grezze in ninjaDB_etl...");
const etlCollections = [
  "games",
  "giochi",
  "giochi_risolti",
  "speedrun",
  "speedrun_game_mapping",
  "temp_categories"
];

etlCollections.forEach((coll) => {
  if (d.getCollectionNames().includes(coll)) {
    adminDb.runCommand({
      renameCollection: "ninjaDB." + coll,
      to: "ninjaDB_etl." + coll
    });
  }
});

print("3. Rinomina delle 4 collezioni finali in ninjaDB...");
adminDb.runCommand({ renameCollection: "ninjaDB.gioco_merged", to: "ninjaDB.games" });
adminDb.runCommand({ renameCollection: "ninjaDB.recensioni", to: "ninjaDB.reviews" });
adminDb.runCommand({ renameCollection: "ninjaDB.speedrun_enriched", to: "ninjaDB.speedruns" });

print("=== STATO FINALE ninjaDB ===");
printjson({
  collezioni_ninjaDB: d.getCollectionNames().sort(),
  games: d.games.countDocuments({}),
  reviews: d.reviews.countDocuments({}),
  speedruns: d.speedruns.countDocuments({}),
  leaderboards: d.leaderboards.countDocuments({})
});