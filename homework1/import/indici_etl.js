use ninjaDB;

// 1. Indici per il merge tra speedrun, speedrun_game_mapping e temp_categories
// (_id è già indicizzato di default; aggiungiamo anche i campi alternativi nel caso il mapping usi speedrun_game_id o category_id)
db.speedrun_game_mapping.createIndex({ speedrun_game_id: 1 }, { name: "etl_mapping_game_id" });
db.temp_categories.createIndex({ category_id: 1 }, { name: "etl_temp_cat_id" });

// 2. Indici per il merge/allineamento tra games, giochi (IGDB) e gioco_merged
db.games.createIndex({ igdb_id: 1 }, { name: "etl_games_igdb_id" });
db.giochi.createIndex({ id: 1 }, { unique: true, name: "etl_giochi_id" });

// 3. Indice per il campionamento/arricchimento tra recensioni e gioco_merged
db.recensioni.createIndex({ "game.join_key": 1 }, { name: "etl_recensioni_join_key" });

print("Indici ETL creati con successo!");