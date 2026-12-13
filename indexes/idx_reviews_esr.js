
db.reviews.createIndex(
  {
    "game.game_type": 1,
    "game.genres": 1,
    "date": -1,
    "playtime_forever_hours": 1
  },
  { name: "index_op2_ESR_genres" }
);

/* scartati
db.reviews.createIndex(
  {
    "game.game_type": 1,
    "date": -1,
    "playtime_forever_hours": 1
  },
  { name: "index_op2_ESR_base" }
);

db.reviews.createIndex(
  {
    "game.game_type": 1,
    "playtime_forever_hours": 1,
    "date": -1
  },
  { name: "index_op2_non_ESR" }
);
*/