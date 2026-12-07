In MongoDB non esistono le `JOIN` automatiche o le chiavi esterne (`FOREIGN KEY ON DELETE CASCADE`) come nei database relazionali: **le operazioni CRUD si eseguono su una collezione alla volta**.

Tuttavia, quando hai dati duplicati tra due collezioni (come `speedruns` e `leaderboards`, oppure `reviews` e il subset `games.reviews`), la buona pratica applicativa è **incapsulare i passi in uno script unico (o transazione multi-documento)** che aggiorna prima la collezione primaria e subito dopo quella derivata, mantenendo la coerenza.

Ecco lo **schema operativo completo (template CRUD)** per ciascuna delle 4 collezioni di `ninjaDB`, da usare come guida per scrivere i file della cartella `crud/`:

| Operazione | Collezione/i coinvolte | Metodo / Operatori principali | Caso d'uso reale in `ninjaDB` |
| --- | --- | --- | --- |
| **1. Create (Insert / Upsert)** | `speedruns` → `leaderboards` | `insertOne()` / `updateOne(..., { upsert: true })` con `$setOnInsert` | Registrazione di una nuova speedrun verificata evitando duplicati sul `_id`. |
| **2. Read (Lettura & Filtri)** | `leaderboards`, `games`, `reviews` | `find()`, `findOne()`, operatori `$gte`, `$in`, `$and`, proiezioni `{ campo: 1 }` | Lettura immediata della Top 10 da `leaderboards` o ricerca giochi per genere, backlog e voto critica. |
| **3. Update (Aggiornamento)** | `leaderboards`, `games` | `$inc`, `$set`, `$push` + `$each` + `$sort` + `$slice: 10` | Inserimento di un nuovo record nell'array annidato `leaderboards.top_runs` mantenendo sempre e solo i migliori 10 tempi. |
| **4. Delete (Cancellazione)** | `speedruns` → `leaderboards` | `deleteOne()`, `$pull`, `aggregate` + `$merge` | Rimozione di una run non valida/cheated da `speedruns` e ricalcolo/aggiornamento della relativa `leaderboards`. |

---

### Schema pratico dei 4 script da mettere nella cartella `crud/`

Puoi organizzare la cartella `crud/` in **4 file separati** (uno per lettera di CRUD), così il professore li legge e li esegue facilmente uno per uno:

#### 1. `crud/01_create_run.js` (Create con Upsert idempotente)

```javascript
const d = db.getSiblingDB("ninjaDB");

// Inserisce una nuova run su speedruns senza duplicarla se l'ID esiste già
const res = d.speedruns.updateOne(
  { _id: "run_demo_001" },
  {
    $setOnInsert: {
      game_id: "yd40551e",
      igdb_id: NumberInt(1),
      category_id: "5dwjlvgk",
      category_name: "Normal",
      player_id: "player_demo_01",
      primary_time_s: 28.4,
      date: "2026-12-06",
      video_url: "https://youtu.be/demo001",
      platform_id: "8gej2n93",
      emulated: false,
      region_id: null
    }
  },
  { upsert: true }
);
printjson(res);

```

#### 2. `crud/02_read_queries.js` (Read su collezione singola)

```javascript
const d = db.getSiblingDB("ninjaDB");

// A) Lettura diretta della Top 10 dalla collezione derivata leaderboards
printjson(
  d.leaderboards.findOne(
    { igdb_id: 1, category_id: "5dwjlvgk" },
    { _id: 0, category_name: 1, total_runs: 1, top_runs: 1 }
  )
);

// B) Ricerca giochi RPG/Action molto in backlog con voto critica >= 85
printjson(
  d.games.find(
    {
      "igdb.genres": { $in: ["Role-playing (RPG)", "Adventure"] },
      "hltb.count_backlog": { $gte: 5000 },
      "metacritic.metascore": { $gte: 85 }
    },
    { _id: 1, "igdb.name": 1, "hltb.count_backlog": 1, "metacritic.metascore": 1 }
  ).sort({ "hltb.count_backlog": -1 }).limit(5).toArray()
);

```

#### 3. `crud/03_update_leaderboard.js` (Update su array annidato con Bounded Array Pattern)

```javascript
const d = db.getSiblingDB("ninjaDB");

// Aggiorna la classifica atomica: incrementa total_runs, aggiunge la run, riordina e taglia a 10
const res = d.leaderboards.updateOne(
  { _id: "1:5dwjlvgk" },
  {
    $inc: { total_runs: NumberInt(1) },
    $push: {
      top_runs: {
        $each: [{
          run_id: "run_demo_001",
          player_id: "player_demo_01",
          primary_time_s: 28.4,
          date: "2026-12-06",
          video_url: "https://youtu.be/demo001",
          platform_id: "8gej2n93",
          emulated: false
        }],
        $sort: { primary_time_s: 1 },
        $slice: 10
      }
    }
  }
);
printjson(res);

```

#### 4. `crud/04_delete_and_sync.js` (Delete + sincronizzazione collezione derivata)

```javascript
const d = db.getSiblingDB("ninjaDB");

// Passo 1: Cancella la run dalla collezione primaria speedruns
const delRes = d.speedruns.deleteOne({ _id: "run_demo_001" });
print("Delete speedruns:", JSON.stringify(delRes));

// Passo 2: Rimuove la run da top_runs e decrementa total_runs nella collezione derivata
const syncRes = d.leaderboards.updateOne(
  { _id: "1:5dwjlvgk" },
  {
    $inc: { total_runs: NumberInt(-1) },
    $pull: { top_runs: { run_id: "run_demo_001" } }
  }
);
print("Sync leaderboards:", JSON.stringify(syncRes));

```

*(Nota per la Relazione – Sezione 4: se viene eliminata una run che era nella Top 10, un semplice `$pull` lascia 9 elementi nell'array invece di 10; per ripristinare il 10° posto esatto si esegue un'aggregazione mirata sulla singola coppia `{ igdb_id, category_id }` in `speedruns` con `$limit: 10` e `$merge` su `leaderboards`. Questo è esattamente il ragionamento critico sulla coerenza dei dati duplicati che il professore vuole leggere nella Sezione 4!)*

Vuoi testare questi 4 script oppure passiamo direttamente agli **indici e `explain()**`?
