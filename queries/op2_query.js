const fs = require("fs");
const res =db.reviews.find(
	{
		"game.game_type": {$eq: "Mainstream"},
		"game.genres": {$in : ["Role-playing (RPG)", "Adventure", "Platform", "Shooter"]},
		"date": { $type: "date" },
		"playtime_forever_hours": {$gte :50},
		$or : [
			{ //CRITICA ENTUSIASTA >= 90
				"source_type": "critic",
				"score.normalized_100": {$gte: 90},
				"publication_name" : {$nin: [null, ""] },
				"text": {$nin: [null, ""]}
			},
			{ //CRITICA NON MOLTO ENTUSIASTA <= 50 
				"source_type": "critic",
				"score.normalized_100": {$lte: 50},
				"publication_name" : {$nin: [null, ""] } ,
				"text": {$nin: [null, ""]}
			},
			{ //utenti non troppo felici e veterani (ore d gioco 50 e passa ore)
			// è imprtante notare ceh 50 ore per gli utenti delusi per un gicoo di genere ad esempio rpg è abbastzna a isolare un campioe signfiicativo
				"source":"steam",
				"source_type": "user",
				"voted_up": false,
				"text": {$nin: [null, ""]}
			},
			{ //steam felice con ore 100 (giocatore davvero soddisfatto)
				"source": "steam",
				"source_type": "user",
				"voted_up": true,
				"playtime_forever_hours": {$gte: 100},
				"text": {$nin: [null, ""]}
			},
			{
				"source": "metacritic",
				"source_type": "user",
				"score.normalized_100": {$lte: 40},
				"text": {$nin: [null, ""]}
			}
		],//or terminato 
		  
	},// parentesi query terminata
	{ //PORJECTION: voglio il gicoo e il gener SICURO
		"game.join_key":1,
		"game.genres": 1,
		"source": 1,
		"source_type": 1,
		"score.normalized_100": 1,
		"voted_up": 1,
		"date":1,
		"author": 1,
		"publication_name":1,
		"text":1		
	},
	{ // options finali, ordiniamo per data e limitiamo i siultati 
		sort : {date: -1 }, //sorting desceding dal piu recente
		limit: 30
	}
).explain("allPlansExecution")


fs.writeFileSync("/home/rosa/Documenti/NinjaDB/op2_after_index.json", EJSON.stringify(res, null, 2));
print("FILE SALVATO:", res.executionStats.executionTimeMillis, "ms | Docs esaminati:", res.executionStats.totalDocsExamined);
