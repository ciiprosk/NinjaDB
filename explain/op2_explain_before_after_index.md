La query di riferimento si trova nel docmento `RELAZIONE.md`:
*Classificare i giochi in base agli score e individuare divergenze tra critica e utenti*
L'operazione si trova nella cartella `queries/op2_query.js`

Per l'analisi degl iindici, le misurazioni sono state effettuate due volte in totale, generando due file distinti che saranno brevemente descritti in questo documento.
La prima misurazione è stata fatta senza l'utilizzo di alcun indice, mentre la seconda è stata fatta su indici composti divisi in tre tipologie principali:
1. Indice composto con tecnica ESR:
	```
		db.reviews.createIndex(
		{
			"game.game_type":1, //Equality
			"date": -1, // Sort
			"playtime_forever": 1 // Range
		},
		{ name: "index_op2_ESR_base"}
	)
	```
2. Indice composto con tecnica ESR ma con campo aggiuntivo E:
	```
	db.reviews.createIndex(
		{
			"game.game_type":1, //Equality
			"game.genres": 1, //E
			"date": -1, // Sort
			"playtime_forever": 1 // Range
		},
		{ name: "index_op2_ESR_genres"3}
	)
	```
3. Indice senza usare la tecnica ESR:
	```
	db.reviews.createIndex(
		{
			"game.game_type":1, //Equality
			"playtime_forever": 1, // Range
			"date": -1
		},
		{name: "index_op2_non_ESR"}
	)
	```


## Explain dell'OPerazione 2 DOPO index
In questo caso sono stati cretai 3 differenti indici composti:
1. Creazione di un indice composto utilizzando la tecnica ESR
2. Creazione di un indice utlizzando la tecnica ESR, è stato creato un indice composto leggeremente esteso
3. Creazione di un indice NON utilizzando la tecnica ESR
