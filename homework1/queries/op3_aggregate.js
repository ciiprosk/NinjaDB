db.speedruns.aggregate([ //Cerchiamo nelle speedrun

  {
    $match: { //le speedrun selezionate hanno...
      igdb_id: { $gt: 0 }, //id di IGDB maggiore di 0
      primary_time_s: { $gt: 0 } //tempo di completamento maggiore di 0
    }
  },

  
  {
    $group: { //speedrun raggruppate per id di gioco IGDB e categoria...
      _id: {
        igdb_id: "$igdb_id",
        category_id: "$category_id"
      }, //...ottenendo questi campi
      category_name: { $first: "$category_name" },
      n_runs: { $sum: 1 },
      best_time: { $min: "$primary_time_s" },
      average_time: { $avg: "$primary_time_s" }
    }
  },


  {
    $sort: {
      n_runs: -1 //ordinamento decrescente
    }
  },

  {
    $limit: 10
  },

 
  {
    $lookup: { //Collega le statistiche di run alle informazioni del gioco
      from: "games",
      localField: "_id.igdb_id",
      foreignField: "_id",
      as: "game" //creiamo un array game, ha tutti i campi di speedrun e games
    }
  },

  {
    $unwind: "$game" //array game viene scomposto, un elemento per ogni documento
  },


  {
    $project: { //selezioniamo solo i campi che ci interessano di game
      _id: 0,
      igdb_id: "$_id.igdb_id",
      game_name: "$game.igdb.name",
      category_id: "$_id.category_id",
      category_name: 1,
      n_runs: 1,
      best_time: 1,
      average_time: 1,
      hltb_time_main: {
        $ifNull: ["$game.hltb.comp_main_med", null]
      },
      metacritic_score: {
        $ifNull: ["$game.metacritic.metascore", null]
      },
      opencritic_score: {
        $ifNull: ["$game.opencritic.average_score", null]
      }
    }
  }
], { allowDiskUse: true }) //in caso di RAM satura, si può accedere al disco per elaborare la pipeline
