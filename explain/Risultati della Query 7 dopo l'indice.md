Query: Quali sono le 5 speedrun più veloci di "The Legend of Zelda: A Link to the Past", sia per hardware originale sia tramite emulatore? (OP7 dell'attività 1)


Indice creato: `idx_speedrun_emulations`
```javascript
db.speedruns.createIndex(
  {
    igdb_id: 1,
    platform_id: 1,
    category_id: 1,
    emulated: 1,
    primary_time_s: 1
  },
  {
    name: "idx_speedrun_emulations"
  }
)
```

L'ordine dei campi segue la regola ESR:
- Uguaglianza di `igdb_id, platform_id, category_id, emulated`
- Ordinamento su `primary_time_s`

Output di `explain("executionStats")` della Query 7 Pre-indice:
- Hardware originale (`emulated: false`):
```javascript
{
  stage: "COLLSCAN",
  nReturned: 5,
  executionTimeMillis: 2235,
  totalKeysExamined: 0,
  totalDocsExamined: 3711182
}
```

- Emulatore (`emulated: true`):
```javascript
{
  stage: "COLLSCAN",
  nReturned: 5,
  executionTimeMillis: 2137,
  totalKeysExamined: 0,
  totalDocsExamined: 3711182
}
```



Output di `explain("executionStats")` della Query 7 Post-indice:
- Hardware originale (`emulated: false`):
```javascript
{
  stage: "IXSCAN",
  nReturned: 5,
  executionTimeMillis: 12,
  totalKeysExamined: 5,
  totalDocsExamined: 5
}
```

- Emulatore (`emulated: true`):
```javascript
{
  stage: "IXSCAN",
  nReturned: 5,
  executionTimeMillis: 11,
  totalKeysExamined: 5,
  totalDocsExamined: 5
}
```

