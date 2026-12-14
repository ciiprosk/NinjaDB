db.speedrun.aggregate([
  {
    $lookup: {
      from: "temp_categories",
      localField: "category_id",
      foreignField: "category_id",
      as: "cat_info"
    }
  },
  {
    $set: {
      category_name: {
        $ifNull: [{ $arrayElemAt: ["$cat_info.name", 0] }, null]
      }
    }
  },
  { $unset: "cat_info" },
  {
    $merge: {
      into: "speedrun",
      on: "_id",
      whenMatched: "replace",
      whenNotMatched: "discard"
    }
  }
])