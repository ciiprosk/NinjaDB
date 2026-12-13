// Top 10 speedrun categoria "Any%" per Marvel's Spider-Man (igdb_id: 19565)

db.leaderboards.findOne(
  {
    igdb_id: 19565,
    category_name: "Any%"
  },
  {
    _id: 0,
    igdb_id: 1,
    category_name: 1,
    total_runs: 1,
    top_runs: 1
  }
);
