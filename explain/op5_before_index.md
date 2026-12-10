## Query
```
db.games.aggregate([
  // 1. Filtra direttamente i giochi appartenenti al franchise "Final Fantasy"
  {
    $match: {
      "igdb.franchises": "Final Fantasy"
    }
  },
  // 2. Ordina per score critica/utenti (Metacritic poi Steam) e infine per engagement HLTB
  {
    $sort: {
      "metacritic.metascore": -1,
      "metacritic.userscore": -1,
      "steam.metascore": -1,
      "steam.userscore": -1,
      "hltb.count_total": -1
    }
  },
  // 3. Proietta e formatta i campi per il confronto
  {
    $project: {
      _id: 0,
      igdb_id: "$_id",
      titolo: "$igdb.name",
      data_uscita: "$igdb.first_release_date",
      franchises: "$igdb.franchises",
      metacritic_metascore: "$metacritic.metascore",
      metacritic_userscore: "$metacritic.userscore",
      steam_metascore: "$steam.metascore",
      steam_userscore: "$steam.userscore",
      steam_positive_ratio: { $round: ["$steam.positive_ratio", 2] },
      hltb_engagement: { $ifNull: ["$hltb.count_total", 0] }
    }
  }
]);
```

# Output

```
"nReturned": 362,
          "executionTimeMillis": 1335,
          "executionTimeMicros": 1335651,
          "totalKeysExamined": 0,
          "totalDocsExamined": 386544,
```

## Commento

Come si può notare nell'output di explain prima della creazione dell'indice, MongoDB è costretto a eseguire una scansione completa dell'intera collezione (```COLLSCAN```), esaminando tutti i 386.544 documenti di games (```totalKeysExamined```: 0) per individuare i soli 362 titoli appartenenti al franchise Final Fantasy, completando l'esecuzione in 1.335 ms, quasi un secondo e mezzo.
