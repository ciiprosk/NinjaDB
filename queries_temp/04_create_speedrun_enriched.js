const d = db.getSiblingDB("NinjaDB");

const source = d.getCollection("speedrun");
const mapping = d.getCollection("speedrun_game_mapping");

const targetName = "speedrun_enriched";

if (d.getCollectionNames().includes(targetName)) {
    throw new Error(
        "speedrun_enriched esiste già. Non verrà sovrascritta."
    );
}

if (mapping.countDocuments({}) !== 49665) {
    throw new Error("Numero inatteso di documenti nella mappatura.");
}

if (mapping.countDocuments({ mapping_status: "mapped" }) !== 28585) {
    throw new Error("Numero inatteso di giochi mappati.");
}

if (source.countDocuments({}) !== 5001253) {
    throw new Error("Numero inatteso di run originali.");
}

print("Inizio creazione speedrun_enriched...");

source.aggregate([
    {
        $lookup: {
            from: "speedrun_game_mapping",
            localField: "game_id",
            foreignField: "_id",
            pipeline: [
                { $match: { mapping_status: "mapped" } },
                { $project: { _id: 0, igdb_id: 1 } }
            ],
            as: "_mapping"
        }
    },
    {
        $set: {
            igdb_id: {
                $cond: [
                    { $gt: [{ $size: "$_mapping" }, 0] },
                    { $arrayElemAt: ["$_mapping.igdb_id", 0] },
                    "$$REMOVE"
                ]
            }
        }
    },
    {
        $unset: "_mapping"
    },
    {
        $out: targetName
    }
], {
    allowDiskUse: true
}).toArray();

const enriched = d.getCollection(targetName);

const result = {
    original_runs: source.countDocuments({}),
    enriched_runs: enriched.countDocuments({}),
    runs_with_igdb_id: enriched.countDocuments({
        igdb_id: { $exists: true }
    }),
    runs_without_igdb_id: enriched.countDocuments({
        igdb_id: { $exists: false }
    })
};

print("=== RISULTATO ===");
printjson(result);
