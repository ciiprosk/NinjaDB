db.games.createIndex(
  { "hltb.count_backlog": 1 },
  { name: "idx_games_hltb_backlog" }
);

db.games.createIndex(
  { "steam.total_reviews": 1 },
  { name: "idx_games_steam_reviews" }
);
