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

## Output

```
          "nReturned": 362,
          "executionTimeMillis": 9,
          "totalKeysExamined": 362,
          "totalDocsExamined": 362,
```

## Commenti

Come si può notare nell'output successivo alla creazione dell'indice multikey ```{ "igdb.franchises": 1 }```, il piano di esecuzione sostituisce la scansione lineare con un accesso diretto tramite indice (```IXSCAN``` seguito da ```FETCH```), leggendo esclusivamente le 362 chiavi e i 362 documenti effettivamente restituiti (```totalKeysExamined```: 362, ```totalDocsExamined```: 362). 

_Nota: l'indice creato è un indice multikey in quanto igdb.franchises è un array di stringhe_

Dal confronto tra il prima e il dopo la craezione dell'indice si nota una riduzione drastica dei documenti ispezionati (da 386.544 a 362) e un abbattimento del tempo di esecuzione da 1.335 ms a 9 ms, data la dimensione ridotta del sottoinsieme filtrato.
