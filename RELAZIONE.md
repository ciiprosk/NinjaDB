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

```json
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
```json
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
```json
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
```json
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
| Indice | OP servite | Stage prima → dopo | docsExamined prima → dopo | keysExamined | nReturned | ms prima → dopo | File explain |
|--------|------------|--------------------|---------------------------|--------------|-----------|-----------------|--------------|

Indici composti – ordine dei campi (se ESR):
Indice scartato (e perchè):


## 6. Query e aggregation
Per ogni pipeline: | Stage | Ruolo (1 riga) |
L'ordine degli stage influisce sulle prestazioni? (1 riga)


## 7. Riflessione critica e uso dell'AI (max 250 parole)
Parti in cui è stata usata l'AI:
Un suggerimento rifiutato e perché:
La decisione di cui siamo meno convinti:
