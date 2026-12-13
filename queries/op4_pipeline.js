const fs = require("fs");

const pipeOp4 = [
  {
    $match: {
      $or: [
        { "hltb.count_backlog": { $type: "number", $gte: 10000 } },
        { "steam.total_reviews": { $gte: 1000 } }
      ]
    }
  },
  {
    $lookup: {
      from: "reviews",
      localField: "join_key",
      foreignField: "game.join_key",
      as: "reviews_from_lookup"
    }
  },
  {
    $addFields: {
      critic_source: {
        $filter: {
          input: "$reviews_from_lookup",
          as: "critics",
          cond: {
            $and: [
              { $eq: ["$$critics.game.game_type", "Indie"] },
              { $eq: ["$$critics.source_type", "critic"] }
            ]
          }
        }
      }
    }
  },
  {
    $addFields: {
      counted_critic_reviews: { $size: "$critic_source" },
      avg_score: { $avg: "$critic_source.score.normalized_100" }
    }
  },
  {
    $match: {
      counted_critic_reviews: { $lte: 10 },
      $or: [
        {
          counted_critic_reviews: 0,
          "steam.positive_ratio": { $gte: 85 }
        },
        {
          counted_critic_reviews: { $gt: 0 },
          avg_score: { $gte: 80 }
        }
      ]
    }
  },
  {
    $project: {
      _id: 1,
      join_key: 1,
      game_name: "$igdb.name",
      first_release_date: "$igdb.first_release_date",
      game_type: {
        $ifNull: [
          { $first: "$critic_source.game.game_type" },
          { $first: "$reviews_from_lookup.game.game_type" }
        ]
      },
      backlog_count: "$hltb.count_backlog",
      steam_total_reviews: "$steam.total_reviews",
      steam_positive_ratio: "$steam.positive_ratio",
      counted_critic_reviews: 1,
      avg_score: 1
    }
  }
];

const res = db.games.aggregate(pipeOp4).explain("allPlansExecution");


const outputPath = "/home/rosa/Documenti/NinjaDB/explain/op4_all_idx.json";
fs.writeFileSync(outputPath, EJSON.stringify(res, null, 2));

const cursorStats = res.stages?.[0]?.$cursor?.executionStats;
if (cursorStats) {
  print(
    "FILE SALVATO:",
    cursorStats.executionTimeMillis,
    "ms | Docs esaminati ($match iniziale):",
    cursorStats.totalDocsExamined
  );
} else {
  print("FILE SALVATO:", outputPath);
}
