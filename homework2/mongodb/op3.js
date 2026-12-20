// Dato il giocatore 'xko2g798' (X), trovare gli altri speedrunner 
// che competono negli stessi giochi e nelle stesse categorie, 
// confrontando i rispettivi tempi e individuando i rivali più competitivi.

db.speedruns.aggregate([

  {
    $match: {
      player_id: "xko2g798",
      igdb_id: { $gt: 0 },
      primary_time_s: { $gt: 0 }
    }
  },

  // speedrun raggruppate per coppia gioco-categoria
  {
    $group: {
      _id: {
        igdb_id: "$igdb_id",
        category_id: "$category_id"
      },
      category_name: { $first: "$category_name" },
      x_runs: { $sum: 1 },
      x_best_time: { $min: "$primary_time_s" }
    }
  },

  //    selezioniamo le 20 coppie gioco-categoria
  //    con il maggior numero di speedrun effettuate da X.
  //    In caso di parità, ordiniamo per ID di gioco e categoria
  //    per rendere deterministica la selezione
  {
    $sort: {
      x_runs: -1,
      "_id.igdb_id": 1,
      "_id.category_id": 1
    }
  },
  {
    $limit: 20
  },

  // Per i rivali, usiamo le stesse coppie gioco-categoria di X
  {
    $lookup: {
      from: "speedruns",

      // Passiamo alla pipeline interna gli ID della coppia
      // e il miglior tempo di X
      let: {
        game_id: "$_id.igdb_id",
        category_id: "$_id.category_id",
        x_time: "$x_best_time"
      },

      pipeline: [
        // Selezioniamo le run della stessa coppia gioco-categoria,
        // con tempi validi, escludendo X e i giocatori "guest"
        {
          $match: {
            $expr: {
              $and: [
                { $eq: ["$igdb_id", "$$game_id"] },
                { $eq: ["$category_id", "$$category_id"] }
              ]
            },
            primary_time_s: { $gt: 0 },
            player_id: {
              $type: "string",
              $nin: ["xko2g798", "guest"]
            }
          }
        },

        //per ogni coppia gioco-categoria, raggruppiamo per
        //id del rivale e suo miglior tempo
        {
          $group: {
            _id: "$player_id",
            rival_best_time: { $min: "$primary_time_s" }
          }
        },

        //calcoliamo la rivalità, differenza in modulo dei migliori tempi
        {
          $set: {
            difference: {
              $abs: {
                $subtract: ["$rival_best_time", "$$x_time"]
              }
            }
          }
        },

        // ordiniamo per differenza di tempo crescente
        {
          $sort: {
            difference: 1,
            _id: 1
          }
        },

        // prendiamo solo il rivale con differenza minima
        {
          $limit: 1
        }
      ],

      // rivale identificato con un array
      as: "rival"
    }
  },

  // estraiamo il rivale dall'array, ottenendo un documento con i suoi dati
  // coppie senza rivali vengono escluse
  {
    $unwind: "$rival"
  },

  // Recuperiamo le informazioni del gioco
  // dalla collezione games tramite l'ID IGDB.
  // Proiettiamo soltanto il nome
  {
    $lookup: {
      from: "games",
      localField: "_id.igdb_id",
      foreignField: "_id",
      pipeline: [
        {
          $project: {
            _id: 0,
            name: "$igdb.name"
          }
        }
      ],
      as: "game"
    }
  },

  {
    $unwind: "$game"
  },


  {
    $project: {
      _id: 0,
      igdb_id: "$_id.igdb_id",
      game_name: "$game.name",
      category_id: "$_id.category_id",
      category_name: 1,
      x_runs: 1,
      x_best_time: 1,
      rival_id: "$rival._id",
      rival_best_time: "$rival.rival_best_time",
      time_difference: "$rival.difference"
    }
  },

  //prima i rivali con tempi più simili a X
  {
    $sort: {
      time_difference: 1
    }
  }

]);
