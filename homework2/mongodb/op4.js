// ======================================================
// OP4 - MONGODB
// Similar Games + Execution Statistics
// Esecuzione diretta in mongosh
// ======================================================

// DATABASE E COLLECTION
use("ninjaDB");

const collection = db.getCollection("games");

// CONFIGURAZIONE
const REFERENCE_TITLE = "Baldur's Gate II: Shadows of Amn";
const OUTPUT_DIR = "/home/rosa/MONGODB";

// PIPELINE OP4
const pipeline = [
    {
        $match: {
            "igdb.name": REFERENCE_TITLE
        }
    },
    {
        $limit: 1
    },
    {
        $lookup: {
            from: "games",
            let: {
                referenceId: "$_id",
                referenceGenres: {
                    $ifNull: ["$igdb.genres", []]
                },
                referenceThemes: {
                    $ifNull: ["$igdb.themes", []]
                },
                referenceDevelopers: {
                    $ifNull: ["$igdb.developers", []]
                },
                referenceFranchises: {
                    $ifNull: ["$igdb.franchises", []]
                }
            },
            pipeline: [
                {
                    $match: {
                        $expr: {
                            $ne: ["$_id", "$$referenceId"]
                        }
                    }
                },
                {
                    $set: {
                        genreScore: {
                            $size: {
                                $setIntersection: [
                                    { $ifNull: ["$igdb.genres", []] },
                                    "$$referenceGenres"
                                ]
                            }
                        },
                        themeScore: {
                            $size: {
                                $setIntersection: [
                                    { $ifNull: ["$igdb.themes", []] },
                                    "$$referenceThemes"
                                ]
                            }
                        },
                        developerScore: {
                            $size: {
                                $setIntersection: [
                                    { $ifNull: ["$igdb.developers", []] },
                                    "$$referenceDevelopers"
                                ]
                            }
                        },
                        franchiseScore: {
                            $size: {
                                $setIntersection: [
                                    { $ifNull: ["$igdb.franchises", []] },
                                    "$$referenceFranchises"
                                ]
                            }
                        }
                    }
                },
                {
                    $set: {
                        similarita: {
                            $add: [
                                "$genreScore",
                                "$themeScore",
                                "$developerScore",
                                "$franchiseScore"
                            ]
                        }
                    }
                },
                {
                    $match: {
                        similarita: { $gt: 0 }
                    }
                },
                {
                    $sort: {
                        similarita: -1,
                        "igdb.name": 1
                    }
                },
                {
                    $limit: 20
                },
                {
                    $project: {
                        _id: 0,
                        igdb_id: "$_id",
                        gioco: "$igdb.name",
                        similarita: 1,

                        metacritic: "$metacritic.metascore",
                        metacriticUserScore: "$metacritic.userscore",
                        opencritic: "$opencritic.average_score",
                        steamPositiveRatio: "$steam.positive_ratio",

                        hltbMain: "$hltb.comp_main_med",
                        hltbPlus: "$hltb.comp_plus_med",
                        hltbCompletionist: "$hltb.comp_100_med"
                    }
                }
            ],
            as: "similarGames"
        }
    },
    {
        $unwind: "$similarGames"
    },
    {
        $replaceRoot: {
            newRoot: "$similarGames"
        }
    },
    {
        $sort: {
            similarita: -1
        }
    }
];

// ======================================================
// 1. ESECUZIONE DELLA QUERY
// ======================================================

const results = collection.aggregate(
    pipeline,
    { allowDiskUse: true }
).toArray();

print("\n========== OP4 RESULTS ==========");
print("Number of results: " + results.length);

results.forEach((game, index) => {
    printjson({
        rank: index + 1,
        ...game
    });
});

// ======================================================
// 2. EXPLAIN EXECUTION STATS
// ======================================================

const explain = collection
    .explain("executionStats")
    .aggregate(
        pipeline,
        { allowDiskUse: true }
    );

print("\n========== OP4 EXECUTION STATS ==========");
printjson(explain);

// ======================================================
// 3. SALVATAGGIO DEI RISULTATI SU FILE
// ======================================================

// mongosh deve essere avviato con permessi di scrittura
// nella directory /home/rosa/MONGODB.

const fs = require("fs");

fs.mkdirSync(OUTPUT_DIR, { recursive: true });

fs.writeFileSync(
    OUTPUT_DIR + "/op4_results.json",
    JSON.stringify(results, null, 2)
);

fs.writeFileSync(
    OUTPUT_DIR + "/op4_explain.json",
    JSON.stringify(explain, null, 2)
);

print("\n========== FILES SAVED ==========");
print(OUTPUT_DIR + "/op4_results.json");
print(OUTPUT_DIR + "/op4_explain.json");
