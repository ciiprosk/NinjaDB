const pipeline = [
  {
    $match: {
      "igdb.name": "Baldur's Gate II: Shadows of Amn"
    }
  },
  {
    $project: {
      _id: 1,
      referenceGenres: { $ifNull: ["$igdb.genres", []] },
      referenceThemes: { $ifNull: ["$igdb.themes", []] }
    }
  },
  {
    $lookup: {
      from: "games",
      let: {
        referenceId: "$_id",
        referenceGenres: "$referenceGenres",
        referenceThemes: "$referenceThemes"
      },
      pipeline: [
        {
          $match: {
            $expr: {
              $and: [
                { $ne: ["$_id", "$$referenceId"] },
                {
                  $or: [
                    {
                      $gt: [
                        {
                          $size: {
                            $setIntersection: [
                              { $ifNull: ["$igdb.genres", []] },
                              "$$referenceGenres"
                            ]
                          }
                        },
                        0
                      ]
                    },
                    {
                      $gt: [
                        {
                          $size: {
                            $setIntersection: [
                              { $ifNull: ["$igdb.themes", []] },
                              "$$referenceThemes"
                            ]
                          }
                        },
                        0
                      ]
                    }
                  ]
                }
              ]
            }
          }
        },
        {
          $project: {
            _id: 1,
            similarGame: "$igdb.name",

            sharedGenres: {
              $setIntersection: [
                { $ifNull: ["$igdb.genres", []] },
                "$$referenceGenres"
              ]
            },

            sharedThemes: {
              $setIntersection: [
                { $ifNull: ["$igdb.themes", []] },
                "$$referenceThemes"
              ]
            },

            // Metriche di qualità e popolarità
            metacritic_score: "$metacritic.metascore",
            metacritic_user_score: "$metacritic.userscore",
            opencritic_average_score: "$opencritic.average_score",
            steam_positive_ratio: "$steam.positive_ratio",
            hltb_comp_main_med: "$hltb.comp_main_med",
            hltb_plus_med: "$hltb.comp_plus_med",
            hltb_comp_100_med: "$hltb.comp_100"
          }
        },
        {
          $addFields: {
            similarityScore: {
              $add: [
                { $size: "$sharedGenres" },
                { $size: "$sharedThemes" }
              ]
            }
          }
        },
        {
          $sort: {
            similarityScore: -1,
            similarGame: 1
          }
        },
        { $limit: 20 }
      ],
      as: "similarGames"
    }
  },
  { $unwind: "$similarGames" },
  { $replaceRoot: { newRoot: "$similarGames" } }
];

// Explain delle prestazioni
print("=== EXPLAIN EXECUTION STATS ===");
const explain = db.games.explain("executionStats").aggregate(pipeline);
printjson(explain);

// Risultati della query
print("=== RISULTATI ===");
const results = db.games.aggregate(pipeline).toArray();
printjson(results);

// Salvataggio dei risultati
const fs = require("fs");
const path = require("path");

const outputDir = "/home/rosa/Documenti/NEO/confronti";

fs.mkdirSync(outputDir, { recursive: true });

fs.writeFileSync(
  path.join(outputDir, "OP4_mongodb_explain.json"),
  EJSON.stringify(explain, null, 2)
);

fs.writeFileSync(
  path.join(outputDir, "OP4_mongodb_risultati.json"),
  EJSON.stringify(results, null, 2)
);

print("File salvati in: " + outputDir);
