//Quali sono le 5 speedrun più veloci di "The Legend of Zelda: A Link to the Past", 
// sia per hardware originale sia tramite emulatore?


// TOP 5 - HARDWARE ORIGINALE
print("=== HARDWARE ORIGINALE ===");

db.speedruns.find(
  {
    igdb_id: 1026,
    platform_id: "83exk6l5",
    category_id: "wk6jz5rd",
    emulated: false,
    primary_time_s: { $gt: 0 }
  },
  {
    _id: 1,
    emulated: 1,
    primary_time_s: 1,
    player_id: 1,
    date: 1,
    video_url: 1
  }
).sort({ primary_time_s: 1 }).limit(5).forEach(printjson);


// TOP 5 - EMULATORE
print("=== EMULATORE ===");

db.speedruns.find(
  {
    igdb_id: 1026,
    platform_id: "83exk6l5",
    category_id: "wk6jz5rd",
    emulated: true,
    primary_time_s: { $gt: 0 }
  },
  {
    _id: 1,
    emulated: 1,
    primary_time_s: 1,
    player_id: 1,
    date: 1,
    video_url: 1
  }
).sort({ primary_time_s: 1 }).limit(5);
