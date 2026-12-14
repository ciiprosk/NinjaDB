# Relazione – [NinjaDB]
Componenti: [Rosa Passaro, IE22700227 - Omar Silano, IE22700120 - Antonio Vitale, IE22700259]

## Dominio e applicazione (max 150 parole)

NinjaDB è una base di dati documentale progettata per l'analisi di mercato dei videogiochi, integrando dati anagrafici, valutazioni di critica e utenti, tempi di completamento e performance competitive.

Il dataset nasce dall'integrazione eterogenea tra dataset statici scaricati da Kaggle (recensioni e punteggi di Metacritic e OpenCritic) ed estrazioni effettuate tramite le rispettive API ufficiali di IGDB (metadati canonici, generi, sviluppatori e franchise), Steam (valutazioni utente e metriche di popolarità), HowLongToBeat (HLTB) (tempi di gioco e backlog) e Speedrun.com (record competitivi).
##### Nota: nel database Speedrun vengono considerate esclusivamente le speedrun verificate da speedrun.com.


L'applicazione consente ad analisti di mercato, publisher e giocatori di confrontare la ricezione critica con il gradimento dell'utenza, individuare titoli poco recensiti con alto backlog e buona critica, e valutare qualità ed engagement di studi e saghe. Permette inoltre di consultare e aggiornare in tempo reale le Top 10 delle speedrun per gioco e categoria, correlando l'attività competitiva con le metriche complessive dei titoli.
## 1. Operazioni e workload
| ID  | Operazione                                                                                                            | Tipo (R/W) | Frequenza stimata (A/M/B) | Campi di filtro/ordinamento                                                                                                                                                                                              | Motivazione della stima (1-2 righe)                                                                                                                        |
| :-: | :-------------------------------------------------------------------------------------------------------------------- | :--------: | :-----------------------: | :----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :--------------------------------------------------------------------------------------------------------------------------------------------------------- |
| OP1 | Recuperare le 10 speedrun più veloci completate al 100% per uno specifico gioco e una specifica categoria di speedrun |     R      |             A             | Filtro: `game_id`, `category_id`. Recupero di `top_runs`, già ordinato per `primary_time_s` crescente e limitato a 10.                                                                                                   | È una funzionalità centrale della pagina di un gioco, consultata frequentemente dagli utenti per visualizzare le migliori prestazioni.                     |
| OP2 | Classificare i giochi in base agli score e individuare divergenze tra critica e utenti                                |     R      |             A             | `game.game_type`, `game.genres`, `date`, `playtime_forever_hours`, `source`, `source_type`, `score.normalized_100`, `voted_up`; ordinamento per `date` decrescente                                                       | Permette di individuare giochi con valutazioni discordanti, escludendo quelli con un numero insufficiente di voti per rendere il confronto significativo.  |
| OP3 | Calcolare l'attività speedrun per gioco e categoria di speedrun, confrontandola con le metriche del gioco             |     R      |             B             | Filtro: `igdb_id > 0`, `primary_time_s > 0`;<br>Raggruppamento: `igdb_id`, `category_id`;<br>Metriche calcolate: numero di run, tempo migliore e tempo medio;<br>Collegamento con `games` tramite `igdb_id` e `_id`. | È un'analisi aggregata che richiede l'elaborazione dello storico delle run e l'integrazione con le metriche del catalogo.                                  |
| OP4 | Individuare giochi Indie popolari o con backlog elevato, poche recensioni critiche e ottime valutazioni               |     R      |             B             | `hltb.count_backlog`, `steam.total_reviews`, `game_type` ("Indie"), `source_type` ("critic"), `score.normalized_100`, `steam.positive_ratio`                                                                             | È un'analisi esplorativa su più collezioni (`games` e `reviews`), eseguita saltuariamente per scoprire titoli Indie di qualità poco coperti dalla critica. |
| OP5 | Confrontare qualità ed engagement per sviluppatore o saga                                                             |     R      |             B             | `developers` o `collections`; raggruppamento, conteggio giochi e score medi; ordinamento per score medio                                                                                                                 | È un'analisi comparativa sul catalogo, che richiede aggregazioni su più giochi e viene presumibilmente eseguita meno frequentemente.                       |
| OP6 | Inserire una nuova speedrun e aggiornare la Top 10 della relativa categoria                                           |     W      |             M             | Identificativo univoco della run; `game_id`, `category_id`, `primary_time_s`.                                                                                                                                            | L'inserimento deve evitare duplicazioni e mantenere aggiornata la leaderboard, ordinata per tempo e limitata a dieci risultati.                            |
| OP7 | Confrontare tempi e numero di run tra hardware originale ed emulatore per gioco e piattaforma                         |     R      |             M             | Filtri: igdb_id, category_id, platform_id, emulated,
primary_time_s > 0.
Ordinamento: primary_time_s crescente.
Campi restituiti: player_id, date, video_url.                                                                                                            | Le community competitive distinguono spesso i record su console reale da quelli su emulatore per garantire parità di condizioni.                           |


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

Esempio per `reviews`:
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
Esempio per `games`:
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
| Indice                                                                                                                    | OP servite            | Stage prima → dopo                                                | docsExamined prima → dopo                               | keysExamined | nReturned | ms prima → dopo | File explain                                                            |
| ------------------------------------------------------------------------------------------------------------------------- | --------------------- | ----------------------------------------------------------------- | ------------------------------------------------------- | ------------ | --------- | --------------- | ----------------------------------------------------------------------- |
| `indexes/idx_reviews_esr`                                                                                                 | 2                     | `COLLSCAN`, `SORT` → `SORT_MERGE` (`4x IXSCAN`), `FETCH`, `LIMIT` | 3.502.237 → 41                                          | 334          | 30        | 6183 → 13       | `op2_before_index.json`, `op2_after_index.json`                         |
| `idx_games_hltb_backlog` in `indexes/indx_pip4_games`<br>e<br>`idx_games_steam_reviews` in `indexes/indx_pip4_games`       | 4                     | `COLLSCAN` → `FETCH, OR, IXSCAN, IXSCAN`                          | 1.560.469 → 1.181.883 (reviews) 386.544 → 7.958 (games) | 0 → 8.062    | 1.234     | 3.052 → 2.693   | `op4_ZERO.json`, `op4_lookup_idx.json`, `op4_all_idx.json`              |
| `indexes/idx_leaderboard_igdb_id_category_name`                                                                           | 1                     | `COLLSCAN` → `IXSCAN`, `FETCH`                                    | 107.928 → 1                                             | 1            | 1         | 434 → 1         | `op1_index.md`                                                          |
| `idx_games_igdb_franchises`                                                                                               | 5                     | `COLLSCAN` → `IXSCAN`, `FETCH`                                    | 386.544 → 362                                           | 362          | 362       | 1.335 → 9       | `op5_before_index.md`, `op5_after_index.md`, `op5_discarded_indexes.md` |
| `idx_speedrun_emulations`                                                                                                 | 7 (`emulated: false`) | `COLLSCAN` → `IXSCAN`, `FETCH`                                    | 3.711.182 → 5                                           | 5            | 5         | 2.573 → 1       | `op7_preindex.json`, `op7_postindex.json`                               |
| `idx_speedrun_emulations`                                                                                                 | 7 (`emulated: true`)  | `COLLSCAN` → `IXSCAN`, `FETCH`                                    | 3.711.182 → 5                                           | 5            | 5         | 2.334 → 0       | `op7_emulated_preindex.json`, `op7_emulated_postindex.json`             |

---
### `index_op2_ESR_genres` su `reviews`
```
{"game.game_type": 1, "game.genres": 1, "date": -1, "playtime_forever_hours": 1}
```
* **Ordine dei campi (ESR):** **Equality** sui primi due campi, (mettendo prima `game.game_type` per sfruttare il filtro a uguaglianza più selettivo sul tipo di gioco e il prefisso comune), poi **Sort** su `date: -1` (per evitare l'ordinamento in memoria), infine **Range** su `playtime_forever_hours: 1` (per filtrare l'intervallo di ore di gioco senza spezzare l'ordinamento).
* **Indice scartato e perché**:
	1. `index_op2_ESR_base` (`{"game.game_type": 1, "date": -1, "playtime_forever_hours": 1}`): scartato perché omette `game.genres`, costringendo a filtrare i generi a valle della scansione e lasciando più documenti da verificare rispetto a `index_op2_ESR_genres`.
	2. `index_op2_non_ESR` (`{"game.game_type": 1, "playtime_forever_hours": 1, "date": -1}`): scartato perché mette il campo di range (`playtime_forever_hours`) prima del sort (`date`), impedendo di sfruttare l'ordinamento dell'indice e costringendo a uno stage `SORT` separato.
	Per gli indici scartati le prestazioni o l'aderenza alla query sono risultate nettamente inferiori rispetto alle soluzioni scelte.

---
### `idx_games_hltb_backlog` e `idx_games_steam_reviews` su `games`

Entrambi gli indici creati non usano un indice composto ESR perché il primo `$match` valuta un `$or` tra due campi diversi, appunto `hltb.count_backlog` e `steam.total_reviews`, senza un `$sort` iniziale. In questo caso due indici non ESR sono più adatti di un indice composto.
* **Indice scartato e perché:** 
	1. Indice composto su hltb.count_backlog e steam.total_reviews (op4_idx_composto.json): scartato perché solo il primo campo funge da prefisso dell'indice, mentre i valori di steam.total_reviews risultano sparsi e non ricercabili direttamente tramite IXSCAN. Poiché MongoDB attiva l'unione indicizzata (OR) solo se tutti i rami dell'$or dispongono di un prefisso indicizzato, l'ottimizzatore ignora l'indice e ricade in COLLSCAN sui 386.544 documenti (totalKeysExamined: 0, 3.549 ms).
---

### `idx_leaderboard_igdb_id_category_name` (`{ igdb_id: 1, category_name: 1 }`)
* **Ordine dei campi (ESR):** **Equality** su entrambi i campi, con prima `igdb_id` per garantire il riutilizzo dell'indice anche per query che cercano tutte le categorie di un singolo gioco senza filtrare per nome categoria.
* **Indice scartato (e perché):**
  * `{ category_name: 1, igdb_id: 1 }` (invertito): non riutilizzabile tramite prefisso per singolo gioco.
  * `{ igdb_id: 1 }` e `{ category_name: 1 }` (singoli): scartato il secondo dal planner; con `findOne` (`LIMIT 1`) scorre le chiavi del gioco (`keysExamined`: 2, `docsExamined`: 2) e senza limite esamina tutti i 12 documenti del gioco prima di filtrare la categoria.

---

### `idx_games_igdb_franchises` (`{ "igdb.franchises": 1 }`)
* **Ordine dei campi (se ESR):** indice singolo multikey (campo array), sufficiente a isolare i 362 titoli prima dell'ordinamento in memoria.
* **Indice scartato (e perché):**
  * `{ "igdb.franchises": 1, "metacritic.metascore": -1, "metacritic.userscore": -1, "steam.metascore": -1, "steam.userscore": -1, "hltb.count_total": -1 }` (composto ESR con i campi di ordinamento): guadagno prestazionale praticamente nullo (9 ms contro 10 ms dell'indice singolo, nonostante l'eliminazione dello stage `SORT`) a fronte di maggior consumo di RAM e costo in scrittura.
  * `{ "metacritic.metascore": -1, "igdb.franchises": 1 }` (non-ESR): 1.667 ms; violando la regola ESR viene ignorato dal Query Planner, ricadendo su un `COLLSCAN`.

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

Query 1 (OP1): Quali sono le migliori 10 speedrun per il gioco "Marvel's Spider-Man" per la categoria di speedrun "Any%"?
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
{
  category_name: 'Any%',
  total_runs: 137,
  igdb_id: 19565,
  top_runs: [
    {
      run_id: 'zxpdr68y',
      player_id: 'xyl5wkvj',
      primary_time_s: 10645,
      date: '2026-03-17',
      video_url: 'https://youtu.be/IUZTb1AKnzI',
      platform_id: 'gde35n6k',
      emulated: false
    },
    {
      run_id: 'yoeq520z',
      player_id: 'xyl5wkvj',
      primary_time_s: 10772,
      date: '2025-08-08',
      video_url: 'https://youtu.be/UB9x65q8KkM',
      platform_id: 'gde35n6k',
      emulated: false
    },
    {
      run_id: 'zx0pjvkz',
      player_id: '8q3q5wqj',
      primary_time_s: 10783,
      date: '2025-08-25',
      video_url: 'https://youtu.be/rqDX5L55nUA',
      platform_id: '4p9zjrer',
      emulated: false
    },
    {
      run_id: 'yd4o2njy',
      player_id: '8q3q5wqj',
      primary_time_s: 10804,
      date: '2025-08-19',
      video_url: 'https://youtu.be/XpQfPMu-UHg',
      platform_id: '4p9zjrer',
      emulated: false
    },
    {
      run_id: 'z5wwl3dz',
      player_id: '8q3q5wqj',
      primary_time_s: 10828,
      date: '2025-08-14',
      video_url: 'https://youtu.be/UUYPkHxg81o',
      platform_id: '4p9zjrer',
      emulated: false
    },
    {
      run_id: 'zpoo8kvm',
      player_id: '8q3q5wqj',
      primary_time_s: 10875,
      date: '2025-08-11',
      video_url: 'https://youtu.be/HjUHkNxbKVE',
      platform_id: '4p9zjrer',
      emulated: false
    },
    {
      run_id: 'zpo946xm',
      player_id: 'xyl5wkvj',
      primary_time_s: 10914,
      date: '2025-06-24',
      video_url: 'https://youtu.be/pgPygBqgD1c',
      platform_id: 'gde35n6k',
      emulated: false
    },
    {
      run_id: 'zx0xd8ez',
      player_id: '8q3q5wqj',
      primary_time_s: 10954,
      date: '2025-07-30',
      video_url: 'https://youtu.be/NUu3nEIFmSw',
      platform_id: '4p9zjrer',
      emulated: false
    },
    {
      run_id: 'zg6onnvm',
      player_id: '8q3q5wqj',
      primary_time_s: 10989,
      date: '2025-07-28',
      video_url: 'https://youtu.be/brEv-tejh5c',
      platform_id: '4p9zjrer',
      emulated: false
    },
    {
      run_id: 'z16pdejm',
      player_id: 'v8l0we48',
      primary_time_s: 11018,
      date: '2025-06-23',
      video_url: 'https://www.youtube.com/watch?v=R27Z3JzcbHQ',
      platform_id: '4p9zjrer',
      emulated: false
    }
  ]
}
```

Query 2 (OP2): Classificare i giochi in base agli score e individuare divergenze tra critica e utenti
```js
db.reviews.find(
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
)
```

Risultato:

|  #  | `join_key`                         | Generi                                                                       | Fonte (`source` / `type`) | `voted_up` | Data (`date`)          | Estratto `text`                                                      |
| :-: | :--------------------------------- | :--------------------------------------------------------------------------- | :------------------------ | :--------: | :--------------------- | :------------------------------------------------------------------- |
|  1  | `crimsonland`                      | Shooter, Arcade                                                              | `steam` / `user`          |   `true`   | `2026-11-08T09:15:29Z` | "Awesome game, just crashes when using splitter gun..."              |
|  2  | `hollowknight`                     | Platform, Adventure                                                          | `steam` / `user`          |   `true`   | `2026-11-08T07:51:26Z` | "Favorite game, but the achievements are kicking my butt..."         |
|  3  | `hollowknight_2023`                | Platform, Adventure                                                          | `steam` / `user`          |   `true`   | `2026-11-08T07:51:26Z` | "Favorite game, but the achievements are kicking my butt..."         |
|  4  | `megamanlegacycollection`          | Shooter, Platform                                                            | `steam` / `user`          |   `true`   | `2026-11-08T04:46:45Z` | "This is a really nice collection with tons of nostalgia..."         |
|  5  | `megamanlegacycollection_2015`     | Shooter, Platform                                                            | `steam` / `user`          |   `true`   | `2026-11-08T04:46:45Z` | "This is a really nice collection with tons of nostalgia..."         |
|  6  | `eventide2thesorcerersmirror`      | Puzzle, Adventure                                                            | `steam` / `user`          |   `true`   | `2026-11-08T04:14:06Z` | "its ok"                                                             |
|  7  | `killingfloor2`                    | Shooter                                                                      | `steam` / `user`          |   `true`   | `2026-11-08T04:04:30Z` | "Faithful to the original, it has spunk--all the FPS goodness..."    |
|  8  | `killingfloor2_2016`               | Shooter                                                                      | `steam` / `user`          |   `true`   | `2026-11-08T04:04:30Z` | "Faithful to the original, it has spunk--all the FPS goodness..."    |
|  9  | `wolfquestanniversaryedition`      | Role-playing (RPG), Simulator                                                | `steam` / `user`          |   `true`   | `2026-11-08T02:43:52Z` | "I LOVE IT PLAY IT PLAY IT PLAY IT NOWWWW ok..."                     |
| 10  | `wolfquestanniversaryedition_2025` | Role-playing (RPG), Simulator                                                | `steam` / `user`          |   `true`   | `2026-11-08T02:43:52Z` | "I LOVE IT PLAY IT PLAY IT PLAY IT NOWWWW ok..."                     |
| 11  | `ravenswatch`                      | Role-playing (RPG), Hack and slash/Beat 'em up, Adventure                    | `steam` / `user`          |  `false`   | `2026-11-07T23:52:12Z` | "Well, this is going to be a salty one. I loved the game..."         |
| 12  | `ravenswatch_2024`                 | Role-playing (RPG), Hack and slash/Beat 'em up, Adventure                    | `steam` / `user`          |  `false`   | `2026-11-07T23:52:12Z` | "Well, this is going to be a salty one. I loved the game..."         |
| 13  | `spades`                           | Racing, Sport, Turn-based strategy (TBS), Adventure, Card & Board Game       | `steam` / `user`          |   `true`   | `2026-11-07T19:13:38Z` | "fun"                                                                |
| 14  | `satisfactory`                     | Simulator, Strategy, Adventure                                               | `steam` / `user`          |   `true`   | `2026-11-07T16:00:29Z` | "I started playing this game just to pass the time..."               |
| 15  | `satisfactory_2024`                | Simulator, Strategy, Adventure                                               | `steam` / `user`          |   `true`   | `2026-11-07T16:00:29Z` | "I started playing this game just to pass the time..."               |
| 16  | `summermemories_2021`              | Role-playing (RPG), Simulator, Adventure                                     | `steam` / `user`          |   `true`   | `2026-11-07T10:00:36Z` | "Enjoyed playing this game."                                         |
| 17  | `zerosievert`                      | Shooter, Role-playing (RPG), Adventure                                       | `steam` / `user`          |   `true`   | `2026-11-07T05:08:50Z` | "A great example of how incredible a game can become..."             |
| 18  | `zerosievert_2024`                 | Shooter, Role-playing (RPG), Adventure                                       | `steam` / `user`          |   `true`   | `2026-11-07T05:08:50Z` | "A great example of how incredible a game can become..."             |
| 19  | `mutantyearzeroroadtoeden`         | Role-playing (RPG), Strategy, Turn-based strategy (TBS), Tactical, Adventure | `steam` / `user`          |  `false`   | `2026-11-07T02:30:32Z` | "I want to like this game. I've tried multiple times..."             |
| 20  | `mutantyearzeroroadtoeden_2018`    | Role-playing (RPG), Strategy, Turn-based strategy (TBS), Tactical, Adventure | `steam` / `user`          |  `false`   | `2026-11-07T02:30:32Z` | "I want to like this game. I've tried multiple times..."             |
| 21  | `wolfquestanniversaryedition`      | Role-playing (RPG), Simulator                                                | `steam` / `user`          |   `true`   | `2026-11-07T02:24:00Z` | "This is one of the most accurate animal game I have ever seen..."   |
| 22  | `wolfquestanniversaryedition_2025` | Role-playing (RPG), Simulator                                                | `steam` / `user`          |   `true`   | `2026-11-07T02:24:00Z` | "This is one of the most accurate animal game I have ever seen..."   |
| 23  | `torchlight`                       | Role-playing (RPG), Hack and slash/Beat 'em up                               | `steam` / `user`          |   `true`   | `2026-11-07T01:19:45Z` | "Addictive. Still relevant. Better than brain rot doom scrolling."   |
| 24  | `wolfquestanniversaryedition`      | Role-playing (RPG), Simulator                                                | `steam` / `user`          |   `true`   | `2026-11-06T18:27:59Z` | "This game is AMAZING. WQ 2.7 was a massive part of my childhood..." |
| 25  | `wolfquestanniversaryedition_2025` | Role-playing (RPG), Simulator                                                | `steam` / `user`          |   `true`   | `2026-11-06T18:27:59Z` | "This game is AMAZING. WQ 2.7 was a massive part of my childhood..." |
| 26  | `witchspringr`                     | Role-playing (RPG)                                                           | `steam` / `user`          |   `true`   | `2026-11-06T08:27:20Z` | "10/10 great story,was able to make me cry on some scenes..."        |
| 27  | `witchspringr_2023`                | Role-playing (RPG)                                                           | `steam` / `user`          |   `true`   | `2026-11-06T08:27:20Z` | "10/10 great story,was able to make me cry on some scenes..."        |
| 28  | `zerosievert`                      | Shooter, Role-playing (RPG), Adventure                                       | `steam` / `user`          |   `true`   | `2026-11-06T08:19:03Z` | "This game is so much fun! I’ve gotten into playing Perma-Death..."  |
| 29  | `zerosievert_2024`                 | Shooter, Role-playing (RPG), Adventure                                       | `steam` / `user`          |   `true`   | `2026-11-06T08:19:03Z` | "This game is so much fun! I’ve gotten into playing Perma-Death..."  |
| 30  | `dragonkinthebanished`             | Role-playing (RPG), Hack and slash/Beat 'em up, Adventure                    | `steam` / `user`          |   `true`   | `2026-11-06T07:43:48Z` | "I'm surprised to say this might be one of my favorite games..."     |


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

| Gioco                                     | Categoria         | N. run | Miglior tempo | Tempo medio   | HLTB (storia principale) | Metacritic | OpenCritic |
| ----------------------------------------- | ----------------- | ------ | ------------- | ------------- | ------------------------ | ---------- | ---------- |
| Link                                      | Individual Level  | 9.706  | 0,983 s       | 11,55 s       | —                        | —          | —          |
| Nintendo World Championships: NES Edition | IGT               | 8.627  | 0,510 s       | 19,46 s       | 5h 02m                   | 73         | 72,87      |
| Getting Over It with Bennett Foddy        | Glitchless        | 7.237  | 1m 02,623s    | 4m 16,15s     | 6h                       | —          | —          |
| The Legend of Zelda: A Link to the Past   | No Major Glitches | 6.345  | 21m 34s       | 1h 24m 31,12s | 15h                      | —          | —          |
| Super Mario Odyssey                       | Any%              | 6.285  | 59m 29s       | 1h 22m 48,83s | 12h 04m 31s              | 97         | 90,85      |
| Super Mario Sunshine                      | Any%              | 6.224  | 1h 13m 33s    | 1h 47m 16,89s | 15h                      | 92         | —          |
| Hades                                     | Any Heat          | 6.068  | 2m 13s        | 8m 56,99s     | 22h                      | 93         | 89,77      |
| Google Minesweeper                        | Any%              | 6.064  | 0,167 s       | 59,19 s       | —                        | —          | —          |
| Super Bear Adventure                      | Single Bears      | 5.593  | 7,44 s        | 35,60 s       | —                        | —          | —          |
| Refunct                                   | Any%              | 5.531  | 2m 18,94s     | 3m 13,48s     | 23m                      | —          | —          |

_Nota:_ `—` _indica un valore non disponibile (_`0` _per HLTB,_ `null` _per Metacritic e OpenCritic). 

| Stage      | Ruolo                                                                                       | L'ordine degli stage influisce sulle prestazioni?                             |
| ---------- | ------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------- |
| `$match`   | Seleziona le speedrun con `igdb_id` e `primary_time_s` maggiori di zero.                    | Sì, conviene eseguirlo all'inizio per ridurre i documenti da elaborare.       |
| `$group`   | Raggruppa le run per gioco e categoria, calcolando conteggio, tempo migliore e tempo medio. | Sì, deve elaborare i documenti filtrati dal `$match`.                         |
| `$sort`    | Ordina i gruppi per numero di run in ordine decrescente.                                    | Sì, deve seguire `$group`, perché ordina un campo calcolato da quest'ultimo.  |
| `$limit`   | Mantiene soltanto le 10 combinazioni con maggiore attività speedrun.                        | Sì, deve seguire `$sort` per selezionare le prime 10.                         |
| `$lookup`  | Collega i risultati alla collezione `games` tramite l'ID IGDB.                              | Sì, dopo `$limit` evita di effettuare collegamenti non necessari.             |
| `$unwind`  | Espande l'array `game`, ottenendo un documento per ogni gioco trovato.                      | Sì, deve seguire `$lookup`, che genera l'array da espandere.                  |
| `$project` | Seleziona i campi finali, comprese le metriche HLTB, Metacritic e OpenCritic.               | Sì, viene posto alla fine per selezionare i campi dopo tutte le elaborazioni. |

Pipeline 2 (OP4): Individuare giochi Indie popolari o con backlog elevato, poche recensioni critiche e ottime valutazioni
```js
db.games.aggregate([
  {
    $match: {
      $or: [
        { "hltb.count_backlog": { $type: "number", $gte: 10000 } },
        { "steam.total_reviews": { $gte: 1000 } }
      ]
    }
  },
  {
    $lookup: {
      from: "reviews",
      localField: "join_key",
      foreignField: "game.join_key",
      as: "reviews_from_lookup"
    }
  },
  {
    $addFields: {
      is_indie_game: {
        $or: [
          { $eq: ["$game_type", "Indie"] },
          {
            $gt: [
              {
                $size: {
                  $filter: {
                    input: "$reviews_from_lookup",
                    as: "rev",
                    cond: { $eq: ["$$rev.game.game_type", "Indie"] }
                  }
                }
              },
              0
            ]
          }
        ]
      },
      critic_source: {
        $filter: {
          input: "$reviews_from_lookup",
          as: "critics",
          cond: {
            $and: [
              { $eq: ["$$critics.game.game_type", "Indie"] },
              { $eq: ["$$critics.source_type", "critic"] }
            ]
          }
        }
      }
    }
  },
  {
    $match: {
      is_indie_game: true
    }
  },
  {
    $addFields: {
      counted_critic_reviews: { $size: "$critic_source" },
      avg_score: { $avg: "$critic_source.score.normalized_100" }
    }
  },
  {
    $match: {
      counted_critic_reviews: { $lte: 10 },
      $or: [
        {
          counted_critic_reviews: 0,
          "steam.positive_ratio": { $gte: 85 }
        },
        {
          counted_critic_reviews: { $gt: 0 },
          avg_score: { $gte: 80 }
        }
      ]
    }
  },
  {
    $project: {
      _id: 1,
      join_key: 1,
      game_name: "$igdb.name",
      first_release_date: "$igdb.first_release_date",
      game_type: {
        $ifNull: [
          "$game_type",
          {
            $ifNull: [
              { $first: "$critic_source.game.game_type" },
              { $first: "$reviews_from_lookup.game.game_type" }
            ]
          }
        ]
      },
      backlog_count: "$hltb.count_backlog",
      steam_total_reviews: "$steam.total_reviews",
      steam_positive_ratio: "$steam.positive_ratio",
      counted_critic_reviews: 1,
      avg_score: 1
    }
  }
]);
```

Risultato:
I documenti restituiti complessivamente dalla pipeline sono 1.234; di seguito viene riportato un estratto dei primi 10 documenti.

| `_id` | `join_key` | `game_name` | `game_type` | `backlog_count` | `steam_total_reviews` | `steam_positive_ratio` | `counted_critic_reviews` | `avg_score` |
| :-: | :--- | :--- | :--- | :-: | :-: | :-: | :-: | :-: |
| 118581 | `variables` | Variables | Indie | 1 | 1005 | 86.97 | 0 | `null` |
| 255877 | `marbleitupultra` | Marble It Up! Ultra | Indie | 19 | 1005 | 92.64 | 0 | `null` |
| 100543 | `scalak` | Scalak | Indie | 124 | 1006 | 97.42 | 0 | `null` |
| 28035 | `magicaldiaryhorsehall` | Magical Diary: Horse Hall | Indie | 1 | 1014 | 90.34 | 0 | `null` |
| 86639 | `exiledkingdoms` | Exiled Kingdoms | Indie | 79 | 1015 | 89.66 | 0 | `null` |
| 116880 | `chinamaoslegacy` | China: Mao's legacy | Indie | 30 | 1015 | 91.92 | 0 | `null` |
| 336893 | `doodleempires` | Doodle Empires | Indie | *n/d* | 1015 | 93.79 | 0 | `null` |
| 133045 | `riftwizard` | Rift Wizard | Indie | 84 | 1020 | 92.65 | 0 | `null` |
| 117054 | `crumble` | Crumble | Indie | 677 | 1022 | 88.16 | 0 | `null` |
| 118815 | `touhoukikeijuuwilybeastandweakestcreature` | Touhou Kikeijuu: Wily Beast and Weakest Creature | Indie | 23 | 1023 | 97.36 | 0 | `null` |


|**Stage**|**Ruolo**|**L'ordine degli stage influisce sulle prestazioni?**|
|---|---|---|
|**`$match`**|Filtro iniziale su `games` prima della `$lookup` che seleziona i giochi con backlog degli utenti $\ge 10.000$ oppure recensioni totali su Steam $\ge 1.000$.|Sì, è fondamentale che sia al primo posto, perché sfrutta gli indici ed evita di eseguire la costosa `$lookup` sull'intera collezione `games` (oltre 386.000 documenti).|
|**`$lookup`**|Esegue la join tra `games` e `reviews` tramite il campo `join_key` (su cui è presente un indice, senza il quale la query diventerebbe estremamente lenta fino ad andare in timeout o _time expired_), salvando le recensioni collegate in `reviews_from_lookup`.|Sì, deve seguire il primo `$match` per limitare le ricerche ai soli giochi filtrati, ma deve precedere i filtri successivi perché `game_type` (Indie) e i dati della critica si trovano in `reviews` e non sempre in `games`.|
|**`$addFields`**|Calcola il booleano `is_indie_game` (valutando in `$or` se `game_type` è `"Indie"` su `games` o in `reviews_from_lookup`) e filtra in `critic_source` le sole recensioni della critica (`source_type` uguale a `"critic"`, es. Metacritic e OpenCritic).|Sì, deve seguire la `$lookup` (da cui dipende) e precedere il `$match` successivo.|
|**`$match`**|Filtra solo i giochi che hanno `is_indie_game` uguale a `true`.|Sì, anticiparlo prima del successivo `$addFields` evita di calcolare conteggi e medie sui giochi non-Indie che verrebbero comunque scartati.|
|**`$addFields`**|Calcola il numero di recensioni della critica (`counted_critic_reviews`) e il punteggio medio (`avg_score`) per ciascun gioco Indie.|Sì, è un vincolo logico stabilito dalla definizione dell'operazione, poiché il `$match` finale filtra proprio sui campi calcolati in questo stage.|
|**`$match`**|Seleziona i giochi con un numero basso di recensioni critiche ($\le 10$), ma con `positive_ratio` di Steam $\ge 85$ (se non ci sono recensioni critiche) oppure `avg_score` $\ge 80$ (se il numero di recensioni critiche è $> 0$).|Sì, posizionarlo prima di `$project` evita di costruire e rinominare campi per moltissimi giochi scartati in questa fase.|
|**`$project`**|Seleziona, rinomina e normalizza i campi finali dell'output (`game_name`, `game_type`, metriche Steam/HLTB e punteggi critica).|Parzialmente, è convenzionalmente usato come stage finale per formattare l'output ed evitare lavoro sui documenti scartati, anche se l'ottimizzatore di MongoDB anticipa comunque una proiezione interna dei campi necessari.|

Pipeline 3 (OP5): Confrontare qualità (punteggi critica e utenti Metacritic/Steam) ed engagement (HLTB) dei videogiochi appartenenti al franchise `"Final Fantasy"`.
```js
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

Risultato:
```js
[
  {
    "igdb_id": 421,
    "titolo": "Final Fantasy IX",
    "data_uscita": "2000-07-07T00:00:00+00:00",
    "franchises": [
      "Final Fantasy"
    ],
    "metacritic_metascore": 94,
    "metacritic_userscore": 89,
    "steam_metascore": 94,
    "steam_userscore": 89,
    "steam_positive_ratio": null,
    "hltb_engagement": 15147
  },
  {
    "igdb_id": 90101,
    "titolo": "Super Smash Bros. Ultimate",
    "data_uscita": "2018-12-07T00:00:00+00:00",
    "franchises": [
      "Metroid",
      "Kirby",
      "The Legend of Zelda",
      "Splatoon",
      "Mario",
      "Donkey Kong",
      "F-Zero",
      "Star Fox",
      "Fire Emblem",
      "Sonic The Hedgehog",
      "Pokémon",
      "Yoshi",
      "Pikmin",
      "Pac-Man",
      "Final Fantasy",
      "Xenoblade",
      "Mega Man",
      "Metal Gear Solid",
      "Bayonetta",
      "Street Fighter",
      "Earthbound",
      "Animal Crossing",
      "Punch-Out!!",
      "Castlevania",
      "Wario",
      "Super Smash Bros.",
      "Kid Icarus"
    ],
    "metacritic_metascore": 93,
    "metacritic_userscore": 87,
    "steam_metascore": 93,
    "steam_userscore": 87,
    "steam_positive_ratio": null,
    "hltb_engagement": 9374
  },
  {
    "igdb_id": 143232,
    "titolo": "Final Fantasy XIV: Endwalker",
    "data_uscita": "2021-12-07T00:00:00+00:00",
    "franchises": [
      "Final Fantasy"
    ],
    "metacritic_metascore": 92,
    "metacritic_userscore": 90,
    "steam_metascore": 92,
    "steam_positive_ratio": null,
    "hltb_engagement": 837
  },
  // ... (356 documenti omessi su 362 totali)
  {
    "igdb_id": 405454,
    "titolo": "Final Fantasy Resonance",
    "data_uscita": "2026-10-22T00:00:00+00:00",
    "franchises": [
      "Final Fantasy"
    ],
    "steam_positive_ratio": null,
    "hltb_engagement": 0
  },
  {
    "igdb_id": 127876,
    "titolo": "Final Fantasy: World Wide Words",
    "data_uscita": "2014-09-16T00:00:00+00:00",
    "franchises": [
      "Final Fantasy"
    ],
    "steam_positive_ratio": null,
    "hltb_engagement": 0
  },
  {
    "igdb_id": 409709,
    "titolo": "Final Fantasy XIII-2 DLC Bundle Pack",
    "data_uscita": null,
    "franchises": [
      "Final Fantasy"
    ],
    "steam_positive_ratio": null,
    "hltb_engagement": 0
  }
]
```

| Stage | Ruolo | L'ordine degli stage influisce sulle prestazioni? |
| ----- | ----- | ------------------------------------------------- |
| `$match` | Filtra i giochi appartenenti al franchise "Final Fantasy". | Sì, va posto per primo per sfruttare l'indice multikey `idx_games_igdb_franchises` ed evitare di ordinare l'intera collezione (`386.544` documenti). |
| `$sort` | Ordina i titoli filtrati in base agli score di critica/utenza e all'engagement HLTB. | Sì, eseguirlo dopo `$match` riduce l'ordinamento in memoria ai soli 362 documenti rilevanti. |
| `$project` | Rinomina i campi, arrotonda `positive_ratio` e sostituisce i valori nulli di engagement con `0`. | Sì, posto alla fine evita di eseguire espressioni e calcoli su documenti che verrebbero scartati o riordinati. |

## 7. Riflessione critica e uso dell'AI (max 250 parole)
L'AI è stata impiegata principalmente per generare e ottimizzare gli script di recupero e pulizia dei dati dalle API di IGDB, Steam e Speedrun.com.
È stata inoltre utilizzata come supporto per la sintassi delle pipeline di aggregazione più articolate.

**Una decisione rifiutata:**
Per ottimizzare la OP4, l'AI aveva suggerito di creare un unico indice composto su `hltb.count_backlog` e `steam.total_reviews`. Abbiamo rifiutato questa proposta dopo averla testata con `explain`: trattandosi di un filtro `$or` su due campi distinti senza ordinamento iniziale, MongoDB ignorava l'indice composto ricadendo in `COLLSCAN`. Abbiamo quindi optato per due indici singoli separati, riuscendo ad attivare una scansione indicizzata in `OR`.

**Una decisione di cui siamo meno convinti:**
Per la Pipeline N.5 (OP3), abbiamo deciso di non realizzare un indice dedicato sulla collezione `speedruns`. L'indice composto `idx_speedrun_emulations`, creato per la Query N.3 (OP7), aveva prodotto ottimi risultati per l'interrogazione prevista, ma non ha migliorato le prestazioni della pipeline. Dalle misurazioni con `explain` è emerso un tempo di esecuzione di 17.196 ms con l'indice, contro 10.036 ms senza, esaminando in entrambi i casi 3.711.182 documenti. Abbiamo quindi preferito non introdurre un ulteriore indice, pur riconoscendo che non è esclusa l'esistenza di una soluzione più efficiente, poiché l'operazione dedicata è stata stimata essere di bassa frequenza.
