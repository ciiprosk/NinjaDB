// use ninjaDB
// 1. CREATE: Nuova speedrun in speedruns (OP6 - parte 1)
//    Tempo 400.5s: entrerà al 5° posto nella leaderboard "527:7dg8pg24"

// i dati sono stati recuerati già da mongodb
db.speedruns.insertOne({
  _id: "run_test_op6_527",
  game_id: "n268oo1p", 
  igdb_id: NumberInt(527),
  category_id: "7dg8pg24",
  category_name: "Any%",
  player_id: "player_test_527",
  primary_time_s: 400.5,
  video_url: "https://youtu.be/test_serious_sam_3_op6", //finto link
  date: "2026-12-07", // risetta il forato del json shcema
  platform_id: "8gej2n93",
  emulated: false,
  region_id: null
});

// 2. CREATE + COERENZA: Nuova recensione utente Steam in reviews e
//    allineamento atomico su games (_id: 527 - Serious Sam 3: BFE)

db.reviews.insertOne({
  _id: ObjectId("693540000000000000000527"),
  game: {
    join_key: "serioussam3bfe",
    igdb_id: NumberInt(527),
    game_type: "Indie",
    genres: ["Shooter", "Puzzle", "Indie"]
  },
  source: "steam",
  source_type: "user",
  score: {
    kind: "recommendation",
    normalized_100: null
  },
  date: ISODate("2026-12-07T10:00:00Z"),
  text: "Azione frenetica vecchio stile, ottimo anche per le speedrun Any%.",
  voted_up: true,
  playtime_forever_hours: 62.5
});

db.games.updateOne(
  { _id: NumberInt(527) },
  {
    $inc: {
      "steam.total_reviews": NumberInt(1),
      "steam.total_positive": NumberInt(1)
    },
    $push: {
      "reviews.steam_users": {
        $each: [{
          review_id: ObjectId("693540000000000000000527"),
          bucket: "steam_positive",
          source: "steam",
          source_type: "user",
          text: "Azione frenetica vecchio stile, ottimo anche per le speedrun Any%.",
          voted_up: true
        }],
        $slice: -6
      }
    }
  }
);
