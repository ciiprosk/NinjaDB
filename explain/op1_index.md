## Query

```
db.leaderboards.findOne(
  {
    igdb_id: 19565,
    category_name: "Any%"
  },
  {
    _id: 0,
    igdb_id: 1,
    category_name: 1,
    total_runs: 1,
    top_runs: 1
  }
);
```

## Output
```json
{
  "executionTimeMillis": 434,
  "executionTimeMicros": 434480,
  "totalKeysExamined": 0,
  "totalDocsExamined": 107928
}
```

## Output dopo inserimento db.leaderboards.createIndex({ igdb_id: 1, category_name: 1 })

```json
{
  "executionTimeMillis": 1,
  "executionTimeMicros": 1370,
  "totalKeysExamined": 1,
  "totalDocsExamined": 1
}
```

## Output dopo cancellazione di { igdb_id: 1, category_name: 1 } e inserimento di { category_name: 1, igdb_id: 1 }

```json
{
  "executionTimeMillis": 0,
  "executionTimeMicros": 771,
  "totalKeysExamined": 1,
  "totalDocsExamined": 1
}
```

## Output dopo cancellazione di { category_name: 1, igdb_id: 1 } e inserimento di indici separati { igdb_id: 1 } e { category_name: 1 }

```json
{
  "executionTimeMillis": 73,
  "executionTimeMicros": 73906,
  "totalKeysExamined": 12,
  "totalDocsExamined": 12
}
```

## Commenti
Come si può vedere dall'output precedente alla creazione manuale di alcun indice, MongoDB esegue una scansione completa della collezione leaderboards (```COLLSCAN```), leggendo tutti i ```107.928``` documenti presenti (```totalKeysExamined```: 0, ```totalDocsExamined```: 107928) per individuare l'unico documento relativo alla categoria ```"Any%"``` di ```Marvel's Spider-Man``` (```nReturned```: 1), impiegando ```434 ms```.

Come si può vedere dall'output successivo alla creazione dell'indice composto ```{ igdb_id: 1, category_name: 1 }```, il piano di esecuzione sostituisce la scansione lineare con un accesso diretto tramite indice (```IXSCAN``` seguito da ```FETCH```), esaminando esattamente 1 sola chiave nell'indice e recuperando 1 solo documento dal disco (```totalKeysExamined```: 1, ```totalDocsExamined```: 1). Dal confronto con il piano precedente emerge una riduzione totale delle letture superflue (da ```107.928``` a ```1``` documento) e un abbattimento del tempo di esecuzione da ```434 ms``` a ```1 ms```.

### Indici scartati

Indice invertito ```{ category_name: 1, igdb_id: 1 }```: Come si può vedere dall'output, per la ricerca esatta su entrambi i campi produce le medesime statistiche (```keysExamined```: 1, ```docsExamined```: 1), ma è stato scartato perché antepone un campo generico (```category_name```, condiviso da migliaia di giochi) all'identificativo del gioco (```igdb_id```), impedendo all'indice di essere riutilizzato per recuperare tutte le categorie di un singolo titolo tramite prefisso senza passare per ```category_name```.

Indici singoli separati ```{ igdb_id: 1 }``` e ```{ category_name: 1 }```: Come si può vedere dall'output, il Query Planner utilizza solo l'indice più selettivo (```igdb_id_1```, scartando ```category_name_1``` nei ```rejectedPlans```), trovando tutte le 12 leaderboard del gioco (```keysExamined```: 12) e dovendole caricare tutte dal disco (```docsExamined```: 12) per filtrare a posteriori la categoria ```"Any%"``` nello stage ```FETCH```, risultando meno efficiente rispetto all'indice composto che isola direttamente l'unico documento cercato.
