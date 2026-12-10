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
## Output dopo indice composto ESR `{ "igdb.franchises": 1, "metacritic.metascore": -1, "metacritic.userscore": -1, "steam.metascore": -1, "steam.userscore": -1, "hltb.count_total": -1 }`

```json
{
  "executionTimeMillis": 3,
  "executionTimeMicros": 3280,
  "totalKeysExamined": 362,
  "totalDocsExamined": 362
}
```

## Output dopo indice composto non-ESR `{ "metacritic.metascore": -1, "igdb.franchises": 1 }`

```json
{
  "executionTimeMillis": 1914,
  "executionTimeMicros": 1914393,
  "totalKeysExamined": 392579,
  "totalDocsExamined": 386544
}
```

### Commento

È stato scartato l'indice composto `{ "igdb.franchises": 1, "metacritic.metascore": -1, "metacritic.userscore": -1, "steam.metascore": -1, "steam.userscore": -1, "hltb.count_total": -1 }` (Equality + Sort), poiché avrebbe aumentato inutilmente l'occupazione in RAM e il costo di scrittura a fronte di un abbattimento dei tempi di soli altri 6 ms (dovuto all'azzeramento del sort) quando l'indice originale `{ "igdb.franchises": 1 }` abbatte già il tempo del 99%.

Al contrario, per curiosità, è stato testato un altro indice `db.games.createIndex({ "metacritic.metascore": -1, "igdb.franchises": 1 })` mettendo prima il voto e poi il franchise (contrario alla regola ESR). È stato scartato in quanto peggiora ulteriormente il tempo rispetto perfino al test senza indici, riportando un `executionTimeMillis` di **1914 ms** dovuto al fatto che MongoDB è costretto a scorrere praticamente l'intero indice da cima a fondo (392.579 chiavi esaminate) e a recuperare continuamente i documenti dal disco (386.544 documenti esaminati) per verificarne il franchise.

