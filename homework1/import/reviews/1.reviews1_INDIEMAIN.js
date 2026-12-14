const d = db.getSiblingDB("ninjaDB");

print("=== 1. PROPAGAZIONE GENRES E COORTE (Indie vs Mainstream) SU reviews ===");
d.reviews.aggregate([
  {
    $lookup: {
      from: "games",
      localField: "game.igdb_id",
      foreignField: "_id",
      pipeline: [{ $project: { _id: 0, genres: { $ifNull: ["$igdb.genres", []] } } }],
      as: "g"
    }
  },
  {
    $set: {
      "game.genres": { $ifNull: [{ $first: "$g.genres" }, []] },
      "game.game_type": {
        $cond: [
          { $in: ["Indie", { $ifNull: [{ $first: "$g.genres" }, []] }] },
          ["Indie"],
          ["Mainstream"]
        ]
      },
      "game.game_type_match_status": "matched_by_igdb_id"
    }
  },
  { $unset: "g" },
  {
    $merge: {
      into: "reviews",
      on: "_id",
      whenMatched: "replace",
      whenNotMatched: "discard"
    }
  }
]);

print("\n=== 2. DISTRIBUZIONE FINALE PER SOURCE E COORTE ===");
printjson(d.reviews.aggregate([
  { $unwind: "$game.game_type" },
  {
    $group: {
      _id: { source: "$source", coorte: "$game.game_type" },
      totale_reviews: { $sum: 1 }
    }
  },
  { $sort: { "_id.source": 1, totale_reviews: -1 } }
]).toArray());
