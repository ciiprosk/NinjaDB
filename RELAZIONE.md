––
# Relazione – [NinjaDB]
Componenti: [Rosa Passaro, IE22700227 - Omar Silano, IE22700120 - Antonio Vitale, IE22700259]

## Dominio e applicazione (max 150 parole)

NinjaDB è una base di dati documentale progettata per l'analisi di mercato dei videogiochi, integrando dati anagrafici, valutazioni di critica e utenti, tempi di completamento e performance competitive.

Il dataset nasce dall'integrazione eterogenea tra dataset statici scaricati da Kaggle (recensioni e punteggi di Metacritic e OpenCritic) ed estrazioni effettuate tramite le rispettive API ufficiali di IGDB (metadati canonici, generi, sviluppatori e franchise), Steam (valutazioni utente e metriche di popolarità), HowLongToBeat (HLTB) (tempi di gioco e backlog) e Speedrun.com (record competitivi).
##### Nota: nel database Speedrun vengono considerate esclusivamente le speedrun verificate da speedrun.com.


L'applicazione consente ad analisti di mercato, publisher e giocatori di confrontare la ricezione critica con il gradimento dell'utenza, individuare titoli poco recensiti con alto backlog e buona critica, e valutare qualità ed engagement di studi e saghe. Permette inoltre di consultare e aggiornare in tempo reale le Top 10 delle speedrun per gioco e categoria, correlando l'attività competitiva con le metriche complessive dei titoli.
## 1. Operazioni e workload
| ID  | Operazione                                                                                                            | Tipo (R/W) | Frequenza stimata (A/M/B) | Campi di filtro/ordinamento                                                                                                         | Motivazione della stima (1-2 righe)                                                                                                                       |
| :-: | :-------------------------------------------------------------------------------------------------------------------- | :--------: | :-----------------------: | :---------------------------------------------------------------------------------------------------------------------------------- | :-------------------------------------------------------------------------------------------------------------------------------------------------------- |
| OP1 | Recuperare le 10 speedrun più veloci completate al 100% per uno specifico gioco e una specifica categoria di speedrun |     R      |             A             | Filtro: `game_id`, `category_id`. Recupero di `top_runs`, già ordinato per `primary_time_s` crescente e limitato a 10.              | È una funzionalità centrale della pagina di un gioco, consultata frequentemente dagli utenti per visualizzare le migliori prestazioni.                    |
| OP2 | Classificare i giochi in base agli score e individuare divergenze tra critica e utenti                                |     R      |             A             | `metacritic.metascore`, `steam.total_positive`, `steam.total_reviews`; divergenza calcolata; `reviews.opencritic`, `reviews.steam`. | Permette di individuare giochi con valutazioni discordanti, escludendo quelli con un numero insufficiente di voti per rendere il confronto significativo. |
| OP3 | Calcolare l'attività speedrun per gioco e categoria di speedrun, confrontandola con le metriche del gioco             |     R      |            B/M            | Filtro e raggruppamento: `game_id`, `category_id`, `player_id`; conteggio run e runner distinti; collegamento con `games`.          | È un'analisi aggregata che richiede l'elaborazione dello storico delle run e l'integrazione con le metriche del catalogo.                                 |
| OP4 | Individuare giochi con backlog elevato, buona valutazione critica e poche recensioni OpenCritic                       |     R      |             B             | `hltb.count_backlog`, `metacritic.metascore`, `opencritic.reviews_count`; ordinamento per backlog decrescente                       | È un'analisi esplorativa, utilizzata per individuare giochi potenzialmente interessanti ma relativamente poco recensiti.                                  |
| OP5 | Confrontare qualità ed engagement per sviluppatore o saga                                                             |     R      |             B             | `developers` o `collections`; raggruppamento, conteggio giochi e score medi; ordinamento per score medio                            | È un'analisi comparativa sul catalogo, che richiede aggregazioni su più giochi e viene presumibilmente eseguita meno frequentemente.                      |
| OP6 | Inserire una nuova speedrun e aggiornare la Top 10 della relativa categoria                                           |     W      |             M             | Identificativo univoco della run; `game_id`, `category_id`, `primary_time_s`.                                                       | L'inserimento deve evitare duplicazioni e mantenere aggiornata la leaderboard, ordinata per tempo e limitata a dieci risultati.                           |
| OP7 | Confrontare tempi e numero di run tra hardware originale ed emulatore per gioco e piattaforma                         |     R      |             M             | `igdb_id`, `category_id`, `emulated`, `platform_id`, `video_url`; ordinamento per `primary_time_s` crescente.                       | Le community competitive distinguono spesso i record su console reale da quelli su emulatore per garantire parità di condizioni.                          |


## 2. Modellazione (max 120 parole per relazione)

Relazione 1: Gioco - Speedrun
Cardinalità: 1-N --> le speedrun si riferiscono ad uno specifico gioco, il quale può avere N speedrun
Scelta: Ibrido. Le run complete vengono memorizzate nella collezione separata `speedrun`, mentre le migliori dieci per ciascuna coppia gioco-categoria vengono mantenute nella collezione `leaderboards`, in documenti contenenti un array limitato a dieci elementi.
Alternativa scartata (eventuale): Embedding completo delle run nel documento `games`, perché avrebbe comportato una crescita potenzialmente incontrollata dei documenti.
Operazioni che motivano la scelta: OP1, OP3, OP6
Rischio al crescere dei dati: Lo storico `speedrun` può crescere senza limiti a livello di collezione, mentre gli array `top_runs` sono bounded. È necessario mantenere la coerenza tra lo storico e le classifiche materializzate.

Esempio per `games`:
-------------------------------------------

```javascript
{
    _id: 527,
    join_key: "serioussam3bfe",
    igdb: {
        name: "Serious Sam 3: BFE"
    }
}
```

Esempio per `leaderboards`:
-------------------------------------------
```javascript
{
    _id: "527:7dg8pg24",
    igdb_id: 527,
    game_id: "n268oo1p",
    category_id: "7dg8pg24",
    category_name: "Any%",
    total_runs: 139,
    top_runs: [
        {
            run_id: "zg67novm",
            player_id: "j2002ylx",
            primary_time_s: 321,
            date: "2025-05-01",
            video_url: "https://www.youtube.com/watch?v=T3t7uA8t41c"
        }
    ]
}
```

Esempio per `speedrun`:
-------------------------------------------
```javascript
{
  _id: "zg67novm",
    game_id: "n268oo1p",
    igdb_id: 527,
    category_id: "7dg8pg24",
    player_id: "j2002ylx",
    primary_time_s: 321,
    date: "2025-05-01",
    video_url: "https://www.youtube.com/watch?v=T3t7uA8t41c",
    platform_id: "8gej2n93",
    emulated: false
}
```


Relazione 2: Gioco - Metriche
Cardinalità: 1-1 opzionale --> Ogni gioco ha un insieme di metriche (se presenti), e ogni insieme di metriche è specifico di un singolo gioco
Scelta: Embedding totale. Favorisce il recupero veloce delle metriche di giochi e categorie di speedrun, ed il costo per incorporare le informazioni non è oneroso e non cambierà al crescere dei dati.
Alternativa scartata (eventuale): 
Operazioni che motivano la scelta: OP2, OP3, OP4, OP5
Rischio al crescere dei dati: Trascurabile, poiché le metriche sono dati aggregati a dimensione prevedibile e non prevedono array a crescita incontrollata.

Esempio: 
-------------------------------------------
```javascript
{
    _id: 527,
    join_key: "serioussam3bfe",
    igdb: {
        name: "Serious Sam 3: BFE",
        first_release_date: "2011-11-22T00:00:00+00:00"
    },
    hltb: {
        count_backlog: 5525,
        count_comp: 1669,
        count_retired: 715,
        count_total: 9609,
        comp_main_med: 36000,
        comp_plus_med: 50400,
        comp_100_med: 87600
    },
    metacritic: {
        metascore: 72,
        metascore_count: 53,
        userscore: 80,
        userscore_count: 806
    },
    steam: {
        total_positive: 5101,
        total_negative: 831,
        total_reviews: 5932,
        positive_ratio: 85.99
    },
    opencritic: {
        average_score: 82.87,
        reviews_count: 313
    }
}
```


Relazione 3: Gioco - Recensioni
Cardinalità: 1-N. Un gioco può avere numerose recensioni, ciascuna associata a un singolo gioco.
Scelta: Embedding limitato. Le recensioni OpenCritic e Steam vengono incorporate nel documento `games`, mantenendo soltanto un campione selezionato per ciascuna fonte.
Alternativa scartata (eventuale): Referencing, perché le recensioni selezionate vengono consultate insieme alle metriche del gioco nell'OP2.
Operazioni che motivano la scelta: OP2
Rischio al crescere dei dati: Trascurabile, poiché gli array sono limitati durante il preprocessing a un massimo di 6 recensioni OpenCritic/MetaCritic (2 positive, 2 neutre e 2 negative se presenti) e 6 di Steam (3 positive e 3 negative se presenti), evitando una crescita incontrollata dei documenti.

Esempio per `games`:
-------------------------------------------
```json
{
    _id: ObjectId("6b05c535a0a9224770a1b601"),
    game: {
        join_key: "serioussam3bfe",
        igdb_id: 527
    },
    source: "steam",
    source_type: "user",
    score: {
        kind: "recommendation",
        normalized_100: null
    },
    text: "An absolute blast for anyone who loves old-school first-person shooters.",
    voted_up: true
}
```
Esempio per `reviews`:
-------------------------------------------
```json
{
    _id: 527,
    igdb: {
        name: "Serious Sam 3: BFE"
    },
    reviews: {
        steam_users: [
            {
                review_id: ObjectId("6b05c535a0a9224770a1b601"),
                bucket: "steam_positive",
                source: "steam",
                source_type: "user",
                voted_up: true
            }
        ]
    }
}
```


## 3. Validazione (max 100 parole)

Vincoli imposti per collezione:

- `games`: `_id` intero ≥ 0, `join_key` minuscola alfanumerica, `igdb.name` non vuoto, punteggi 0-100. Principalmente per evitare duplicati, join con `reviews` rotti e scale errate.
- `reviews`: `source` e `source_type` come enum, `text` non vuoto. Impediscono fonti non normalizzate e recensioni vuote.
- `speedruns`: `primary_time_s` ≥ 0, `date` in formato YYYY-MM-DD. Evitano tempi negativi e date errate.
- `leaderboards`: `top_runs` con `maxItems: 10`. Garantisce un array limitato.

Esempio di inserimento rifiutato: `speedruns` → `primary_time_s` < 0 → `Document failed validation` (codice 121)

```js
db.speedruns.insertOne({
  _id: 'm3orkgwm', game_id: 'pd0w2vw1', igdb_id: 19565,
  category_id: 'q25776jd', player_id: 'zxzpw7ej',
  primary_time_s: -120, date: '2018-09-10'
})
// MongoServerError: Document failed validation
// propertiesNotSatisfied: primary_time_s → failingOperatorName: "minimum"
```

Vincolo NON imposto e motivo: L'obbligatorietà delle metriche e recensioni metacritic/opencritic in `games` è stata esclusa perché molti titoli indie non ricevono copertura dalla critica specializzata ma solo valutazioni utente, senza per questo invalidare le analisi di mercato.


## 4. CRUD (max 80 parole)
| Operazione                                               | File                             | OP di riferimento (sezione 1) |
| -------------------------------------------------------- | -------------------------------- | ----------------------------- |
| Create (inserimento speedrun e recensione)               | `crud/1_createSpeedrunReview.js` | OP6                           |
| Read (lettura Top 10 e scheda gioco con subset)          | `crud/2_readLeaderboardGame.js`  | OP1, OP2                      |
| Update (`$push`/`$sort`/`$slice` + `upsert` leaderboard) | `crud/3_updateLeaderboard.js`    | OP6                           |
| Delete (`$pull` su array annidato e riallineamento)      | `crud/4_delete.js`               | OP1, OP6                      |

**Coerenza dei dati duplicati:** La coerenza tra le collezioni master (`games, reviews, speedruns`) e i dati denormalizzati è garantita da aggiornamenti applicativi coordinati:
- **Recensioni:** ogni inserimento o cancellazione in `reviews` aggiorna contestualmente i contatori aggregati (`$inc`) e la finestra _Subset_ `games.reviews.steam_users` (`$push` con `$slice: -6` o `$pull`).
- **Classifiche di Leaderboards:** l'inserimento di una nuova run aggiorna `leaderboards` in _write-through_ (`upsert` con `$sort` e `$slice: 10`), mentre la cancellazione ricalcola la Top 10 reale da `speedruns`.

## 5. Indici (max 100 parole per indice)
| Indice                    | OP servite            | Stage prima → dopo             | docsExamined prima → dopo | keysExamined | nReturned | ms prima → dopo | File explain                                                |
| ------------------------- | --------------------- | ------------------------------ | ------------------------- | ------------ | --------- | --------------- | ----------------------------------------------------------- |
| INDICE DI ROSA            |                       |                                |                           |              |           |                 |                                                             |
| `indexes/idx_leaderboard_igdb_id_category_name`        | 1         | `COLLSCAN` → `IXSCAN`, `FETCH` | 107.928 → 1               | 1            | 1         | 434 → 1         | `op1_index.md`                    |
| `idx_games_igdb_franchises`                  | 5         | `COLLSCAN` → `IXSCAN`, `FETCH` | 386.544 → 362             | 362          | 362       | 1.335 → 9       | `op5_before_index.md`, `op5_after_index.md`, `op5_discarded_indexes.md`                     |
| `idx_speedrun_emulations` | 7 (`emulated: false`) | `COLLSCAN` → `IXSCAN`, `FETCH` | 3.711.182 → 5             | 5            | 5         | 2.573 → 1       | `op7_preindex.json`, `op7_postindex.json`                   |
| `idx_speedrun_emulations` | 7 (`emulated: true`)  | `COLLSCAN` → `IXSCAN`, `FETCH` | 3.711.182 → 5             | 5            | 5         | 2.334 → 0       | `op7_emulated_preindex.json`, `op7_emulated_postindex.json` |

Indici composti – ordine dei campi (se ESR):
- INDICE DI ROSA### INDICE DI ROSA
* **Ordine dei campi (se ESR):** ...
* **Indice scartato (e perché):** ...

---

### `idx_leaderboards_igdb_category` (`{ igdb_id: 1, category_name: 1 }`)
* **Ordine dei campi (ESR):** **Equality** su entrambi i campi, con prima `igdb_id` per garantire il riutilizzo dell'indice anche per query che cercano tutte le categorie di un singolo gioco senza filtrare per nome categoria.
* **Indice scartato (e perché):**
  * `{ category_name: 1, igdb_id: 1 }` (invertito): non riutilizzabile tramite prefisso per singolo gioco.
  * `{ igdb_id: 1 }` e `{ category_name: 1 }` (singoli): esaminano tutti i 12 documenti del gioco prima di filtrare.

---

### `idx_games_franchises` (`{ "igdb.franchises": 1 }`)
* **Ordine dei campi (se ESR):** indice singolo multikey (campo array), sufficiente a isolare i 362 titoli prima dell'ordinamento in memoria.
* **Indice scartato (e perché):**
  * `{ "igdb.franchises": 1, "metacritic.metascore": -1, "metacritic.userscore": -1, "steam.metascore": -1, "steam.userscore": -1, "hltb.count_total": -1 }` (composto ESR con i campi di ordinamento): guadagno trascurabile (6 ms) a fronte di maggior consumo di RAM e costo in scrittura.
  * `{ "metacritic.metascore": -1, "igdb.franchises": 1 }` (non-ESR): 1.914 ms, peggiore del `COLLSCAN`.

---

### `idx_speedrun_emulations`
* **Ordine dei campi (ESR):**
  * **Equality:** `igdb_id`, `platform_id`, `category_id`, `emulated` (filtro speedrun).
  * **Sort:** `primary_time_s` (ordinamento crescente).
  * **Range:** `primary_time_s` (filtro tempi maggiori di zero).
* **Indice scartato (e perché):** nessun indice specifico creato per la pipeline OP3; l'indice composto esistente rallentava l'esecuzione (17.196 ms vs 10.036 ms senza indice) a parità di documenti esaminati, preferendo così la scansione completa.


## 6. Query e aggregation
Per ogni pipeline: | Stage | Ruolo (1 riga) |
L'ordine degli stage influisce sulle prestazioni? (1 riga)

Query 1 (OP1): ...
```js
// Top 10 speedrun categoria "Any%" per Marvel's Spider-Man (igdb_id: 19565)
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

Risultato:
```js
```

Query 2 (OP2): ...
```js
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
```

Risultato:
```js
```

Query 3 (OP7): Quali sono le 5 speedrun più veloci di "The Legend of Zelda: A Link to the Past", sia per hardware originale sia tramite emulatore?
```js
// TOP 5 - HARDWARE ORIGINALE
print("=== HARDWARE ORIGINALE ===");

db.speedruns.find(
  {
    igdb_id: 1026,
    platform_id: "83exk6l5",
    category_id: "wk6jz5rd",
    emulated: false,
    primary_time_s: { $gt: 0 }
  },
  {
    _id: 1,
    emulated: 1,
    primary_time_s: 1,
    player_id: 1,
    date: 1,
    video_url: 1
  }
).sort({ primary_time_s: 1 }).limit(5).forEach(printjson);


// TOP 5 - EMULATORE
print("=== EMULATORE ===");

db.speedruns.find(
  {
    igdb_id: 1026,
    platform_id: "83exk6l5",
    category_id: "wk6jz5rd",
    emulated: true,
    primary_time_s: { $gt: 0 }
  },
  {
    _id: 1,
    emulated: 1,
    primary_time_s: 1,
    player_id: 1,
    date: 1,
    video_url: 1
  }
).sort({ primary_time_s: 1 }).limit(5);
```

Risultato:
```js
=== HARDWARE ORIGINALE ===
{
  _id: 'y82jnp1y',
  player_id: '0jm0lrn8',
  primary_time_s: 1297,
  video_url: 'https://www.twitch.tv/videos/640221868',
  date: '2020-06-03',
  emulated: false
}
{
  _id: 'yodwe6dm',
  player_id: 'v81y2lq8',
  primary_time_s: 1297,
  video_url: 'https://www.youtube.com/watch?v=l-XXA1utfXo',
  date: '2022-11-18',
  emulated: false
}
{
  _id: 'pydvg6xy',
  player_id: 'zxz7r4jq',
  primary_time_s: 1298,
  video_url: 'https://www.twitch.tv/videos/206832613',
  date: '2016-10-24',
  emulated: false
}
{
  _id: 'mrdjd97z',
  player_id: 'qjolw50j',
  primary_time_s: 1299,
  video_url: 'https://www.youtube.com/watch?v=rItQk_RttOk',
  date: '2024-12-09',
  emulated: false
}
{
  _id: 'y652el1z',
  player_id: 'zxzo7yn8',
  primary_time_s: 1301,
  video_url: 'https://www.twitch.tv/videos/665791591',
  date: '2020-06-17',
  emulated: false
}
=== EMULATORE ===
{
  _id: 'ylpjx6km',
  player_id: '5j5zmpnj',
  primary_time_s: 1314,
  video_url: 'https://www.twitch.tv/videos/2408724704',
  date: '2025-03-18',
  emulated: true
}
{
  _id: 'y21wx69z',
  player_id: 'qjolw50j',
  primary_time_s: 1317,
  video_url: 'https://www.twitch.tv/videos/528478295',
  date: '2019-12-30',
  emulated: true
}
{
  _id: 'y2qp45jy',
  player_id: 'kjp6op48',
  primary_time_s: 1318,
  video_url: 'https://www.youtube.com/watch?v=JIEpowbZmv0',
  date: '2018-11-01',
  emulated: true
}
{
  _id: 'm7eee85z',
  player_id: 'xz22y6nx',
  primary_time_s: 1320,
  video_url: 'https://youtu.be/bkUlod--goE',
  date: '2025-03-12',
  emulated: true
}
{
  _id: 'y4kd46dm',
  player_id: '5j5zmpnj',
  primary_time_s: 1320,
  video_url: 'https://www.twitch.tv/videos/2054177944',
  date: '2024-01-31',
  emulated: true
}
```

Nel caso analizzato, le cinque migliori speedrun su hardware originale presentano tempi compresi tra 1297 e 1301 secondi, mentre quelle tramite emulatore presentano tempi compresi tra 1314 e 1320 secondi. Nel campione considerato, le prestazioni migliori sono quindi quelle ottenute su hardware originale.


Pipeline 1 (OP3): Calcolare l'attività speedrun per gioco e categoria di speedrun, confrontandola con le metriche del gioco.

```js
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
```

Risultato:
```js
```

| Stage      | Ruolo                                                                                       | L'ordine degli stage influisce sulle prestazioni?                             |
| ---------- | ------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------- |
| `$match`   | Seleziona le speedrun con `igdb_id` e `primary_time_s` maggiori di zero.                    | Sì, conviene eseguirlo all'inizio per ridurre i documenti da elaborare.       |
| `$group`   | Raggruppa le run per gioco e categoria, calcolando conteggio, tempo migliore e tempo medio. | Sì, deve elaborare i documenti filtrati dal `$match`.                         |
| `$sort`    | Ordina i gruppi per numero di run in ordine decrescente.                                    | Sì, deve seguire `$group`, perché ordina un campo calcolato da quest'ultimo.  |
| `$limit`   | Mantiene soltanto le 10 combinazioni con maggiore attività speedrun.                        | Sì, deve seguire `$sort` per selezionare le prime 10.                         |
| `$lookup`  | Collega i risultati alla collezione `games` tramite l'ID IGDB.                              | Sì, dopo `$limit` evita di effettuare collegamenti non necessari.             |
| `$unwind`  | Espande l'array `game`, ottenendo un documento per ogni gioco trovato.                      | Sì, deve seguire `$lookup`, che genera l'array da espandere.                  |
| `$project` | Seleziona i campi finali, comprese le metriche HLTB, Metacritic e OpenCritic.               | Sì, viene posto alla fine per selezionare i campi dopo tutte le elaborazioni. |

Pipeline 2 (OP?): ...
```js
```

Risultato:
```
```

| Stage | Ruolo | L'ordine degli stage influisce sulle prestazioni? |
| ----- | ----- | ------------------------------------------------- |
|       |       |                                                   |

Pipeline 3 (OP?): ...
```js
```

Risultato:
```
```

| Stage | Ruolo | L'ordine degli stage influisce sulle prestazioni? |
| ----- | ----- | ------------------------------------------------- |
|       |       |                                                   |

## 7. Riflessione critica e uso dell'AI (max 250 parole)
Parti in cui è stata usata l'AI:
Un suggerimento rifiutato e perché:
La decisione di cui siamo meno convinti:
