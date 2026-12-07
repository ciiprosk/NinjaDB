––
# Relazione – [NinjaDB]
Componenti: [Rosa Passaro, IE22700227 - Omar Silano, IE22700120 - Antonio Vitale, IE22700259]

## Dominio e applicazione (max 150 parole)

Nota: nel database Speedrun, solo le speedrun che sono verificate da speedrun.com

## 1. Operazioni e workload
| ID  | Operazione                                                                                                            | Tipo (R/W) | Frequenza stimata (A/M/B) | Campi di filtro/ordinamento                                                                                                         | Motivazione della stima (1-2 righe)                                                                                                                       |
| :-: | :-------------------------------------------------------------------------------------------------------------------- | :--------: | :-----------------------: | :---------------------------------------------------------------------------------------------------------------------------------- | :-------------------------------------------------------------------------------------------------------------------------------------------------------- |
| OP1 | Recuperare le 10 speedrun più veloci completate al 100% per uno specifico gioco e una specifica categoria di speedrun |     R      |             A             | Filtro: `game_id`, `category_id`. Recupero di `top_runs`, già ordinato per `primary_time_s` crescente e limitato a 10.              | È una funzionalità centrale della pagina di un gioco, consultata frequentemente dagli utenti per visualizzare le migliori prestazioni.                    |
| OP2 | Classificare i giochi in base agli score e individuare divergenze tra critica e utenti                                |     R      |             A             | `metacritic.metascore`, `steam.total_positive`, `steam.total_reviews`; divergenza calcolata; `reviews.opencritic`, `reviews.steam`. | Permette di individuare giochi con valutazioni discordanti, escludendo quelli con un numero insufficiente di voti per rendere il confronto significativo. |
| OP3 | Calcolare l'attività speedrun per gioco e categoria di speedrun, confrontandola con le metriche del gioco             |     R      |            B/M            | Filtro e raggruppamento: `game_id`, `category_id`, `player_id`; conteggio run e runner distinti; collegamento con `games`.          | È un'analisi aggregata che richiede l'elaborazione dello storico delle run e l'integrazione con le metriche del catalogo.                                 |
| OP4 | Individuare giochi con backlog elevato, buona valutazione critica e poche recensioni OpenCritic                       |     R      |             B             | `hltb.count_backlog`, `metacritic.metascore`, `opencritic.reviews_count`; ordinamento per backlog decrescente                       | È un'analisi esplorativa, utilizzata per individuare giochi potenzialmente interessanti ma relativamente poco recensiti.                                  |
| OP5 | Confrontare qualità ed engagement per sviluppatore o saga                                                             |     R      |             B             | `developers` o `collections`; raggruppamento, conteggio giochi e score medi; ordinamento per score medio                            | È un'analisi comparativa sul catalogo, che richiede aggregazioni su più giochi e viene presumibilmente eseguita meno frequentemente.                      |
| OP6 | Inserire una nuova speedrun e aggiornare la Top 10 della relativa categoria                                           |     W      |             M             | Identificativo univoco della run; `game_id`, `category_id`, `primary_time_s`.                                                       | L'inserimento deve evitare duplicazioni e mantenere aggiornata la leaderboard, ordinata per tempo e limitata a dieci risultati.                           |


## 2. Modellazione (max 120 parole per relazione)

Relazione 1: Gioco - Speedrun
Cardinalità: 1-N --> le speedrun si riferiscono ad uno specifico gioco, il quale può avere N speedrun
Scelta: Ibrido. Le run complete vengono memorizzate nella collezione separata `speedrun`, mentre le migliori dieci per ciascuna coppia gioco-categoria vengono mantenute nella collezione `leaderboards`, in documenti contenenti un array limitato a dieci elementi.
Alternativa scartata (eventuale): Embedding completo delle run nel documento `games`, perché avrebbe comportato una crescita potenzialmente incontrollata dei documenti.
Operazioni che motivano la scelta: OP1, OP3, OP6
Rischio al crescere dei dati: Lo storico `speedrun` può crescere senza limiti a livello di collezione, mentre gli array `top_runs` sono bounded. È necessario mantenere la coerenza tra lo storico e le classifiche materializzate.

Esempio per `leaderboards`:
-------------------------------------------
```json
{
  "_id": "6b1181a57c27b097b44a1b6f",
  "game_id": "pd0w2vw1",
  "category_id": "7dg068xk",
  "top_runs": [
    {
      "run_id": "zpwvr0xy",
      "player_id": "v8l0we48",
      "primary_time_s": 1880,
      "date": "2023-08-14",
      "video_url": "https://www.youtube.com/watch?v=iG-lSS4H1gA"
    },
    {
      "run_id": "zx8p0qem",
      "player_id": "v8l0we48",
      "primary_time_s": 1906,
      "date": "2022-11-04",
      "video_url": "https://www.youtube.com/watch?v=MA2uIZyrvhM"
    },
    {
      "run_id": "m3xvngdm",
      "player_id": "v8l0we48",
      "primary_time_s": 1930,
      "date": "2022-10-19",
      "video_url": "https://www.youtube.com/watch?v=huEDzrvHd0A"
    },
    {
      "run_id": "yodlq5dm",
      "player_id": "v8l0we48",
      "primary_time_s": 1945,
      "date": "2022-09-17",
      "video_url": "https://www.youtube.com/watch?v=lIUN36SUwVs"
    },
    {
      "run_id": "y8jjd6dz",
      "player_id": "v8l0we48",
      "primary_time_s": 1959,
      "date": "2022-01-15",
      "video_url": "https://www.youtube.com/watch?v=nzv6fogwZ8k"
    },
    {
      "run_id": "zqjl89rm",
      "player_id": "8q64qv0j",
      "primary_time_s": 2005,
      "date": "2023-08-27",
      "video_url": "https://www.twitch.tv/videos/1911209364"
    },
    {
      "run_id": "ydeo91qm",
      "player_id": "v8l0we48",
      "primary_time_s": 2034,
      "date": "2021-11-02",
      "video_url": "https://www.youtube.com/watch?v=EKq5tFrAunc"
    },
    {
      "run_id": "zq00p98y",
      "player_id": "5j5wonqj",
      "primary_time_s": 2067,
      "date": "2022-01-17",
      "video_url": "https://youtu.be/0Bogtt_JlzE"
    },
    {
      "run_id": "y42j9rkm",
      "player_id": "v8l0we48",
      "primary_time_s": 2068,
      "date": "2021-03-13",
      "video_url": "https://www.youtube.com/watch?v=OGyCJrynIoA"
    },
    {
      "run_id": "yl68od3y",
      "player_id": "8q64qv0j",
      "primary_time_s": 2070,
      "date": "2023-08-25",
      "video_url": "https://www.twitch.tv/videos/1909560813"
    }
  ]
}
```

Esempio per `speedrun`:
-------------------------------------------
```json
{
  _id: 'zpwvr0xy',
  game_id: 'pd0w2vw1',
  category_id: '7dg068xk',
  player_id: 'v8l0we48',
  primary_time_s: 1880,
  video_url: 'https://www.youtube.com/watch?v=iG-lSS4H1gA',
  date: '2023-08-14',
  platform_id: '4p9zjrer',
  emulated: false,
  region_id: null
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
  "_id": 19565,
  "join_key": "marvelsspiderman",
  "igdb": {
    "name": "Marvel's Spider-Man",
    "first_release_date": "2018-09-07T00:00:00+00:00",
    "genres": [
      "Hack and slash/Beat 'em up",
      "Adventure"
    ],
    "platforms": ["PlayStation 4"],
    "themes": [
      "Action",
      "Stealth",
      "Drama",
      "Open world"
    ],
    "collections": ["Marvel's Spider-Man"],
    "franchises": ["Spider-Man", "Marvel"],
    "developers": [
      "Sony Interactive Entertainment",
      "Insomniac Games"
    ]
  },
  "hltb": {
    "count_playing": 66,
    "count_backlog": 3304,
    "count_comp": 12553,
    "count_retired": 217,
    "count_total": 17854,
    "comp_main": 61213,
    "comp_main_med": 61200,
    "comp_plus": 91791,
    "comp_plus_med": 90000,
    "comp_100": 126790,
    "comp_100_med": 122400,
    "platform_breakdown": [
      {
        "platform_comp_main": 18000,
        "platform_comp_plus": 0,
        "platform_comp_100": 37920,
        "platform_comp_low": 14400,
        "platform_comp_high": 46800
      }
    ]
  },
  "metacritic": {
    "metascore": 87,
    "metascore_count": 116,
    "userscore": 87,
    "userscore_count": 10686
  },
  "steam": {
    "metascore": 87,
    "is_metacritic_fallback": false
  },
  "opencritic": {
    "average_score": 87.31,
    "reviews_count": 2649
  },
  "games_source_join_keys": [
    "marvelsspiderman_2018",
    "marvelsspiderman"
  ]
}
```


Relazione 3: Gioco - Recensioni
Cardinalità: 1-N. Un gioco può avere numerose recensioni, ciascuna associata a un singolo gioco.
Scelta: Embedding limitato. Le recensioni OpenCritic e Steam vengono incorporate nel documento `games`, mantenendo soltanto un campione selezionato per ciascuna fonte.
Alternativa scartata (eventuale): Referencing, perché le recensioni selezionate vengono consultate insieme alle metriche del gioco nell'OP2.
Operazioni che motivano la scelta: OP2
Rischio al crescere dei dati: Trascurabile, poiché gli array sono limitati durante il preprocessing a un massimo di 6 recensioni OpenCritic/MetaCritic (2 positive, 2 neutre e 2 negative se presenti) e 6 di Steam (3 positive e 3 negative se presenti), evitando una crescita incontrollata dei documenti.

Esempio:
-------------------------------------------
```json
{
  _id: 19565,
  join_key: 'marvelsspiderman',
  igdb: {
    name: "Marvel's Spider-Man",
    first_release_date: '2018-09-07T00:00:00+00:00',
    genres: [
      "Hack and slash/Beat 'em up",
      'Adventure'
    ],
    platforms: [
      'PlayStation 4'
    ],
    themes: [
      'Action',
      'Stealth',
      'Drama',
      'Open world'
    ],
    collections: [
      "Marvel's Spider-Man"
    ],
    franchises: [
      'Spider-Man',
      'Marvel'
    ],
    developers: [
      'Sony Interactive Entertainment',
      'Insomniac Games'
    ]
  },
  hltb: {
    count_backlog: 3304,
    count_comp: 12553,
    count_retired: 217,
    count_total: 17854,
    comp_main_med: 61200,
    comp_plus_med: 90000,
    comp_100_med: 122400,
    platform_breakdown: [
      {
        platform_comp_main: 18000,
        platform_comp_plus: 0,
        platform_comp_100: 37920,
        platform_comp_high: 46800
      }
    ]
  },
  metacritic: {
    metascore: 87,
    metascore_count: 116,
    userscore: 87,
    userscore_count: 10686
  },
  steam: {
    metascore: 87,
    is_metacritic_fallback: false
  },
  opencritic: {
    average_score: 87.31,
    reviews_count: 2649
  },
  games_source_join_keys: [
    'marvelsspiderman_2018',
    'marvelsspiderman'
  ],
  reviews: {
    critic_reviews: [
      {
        review_id: ObjectId('6b05c51fa0a92247708e8199'),
        bucket: 'critic_medium',
        source: 'opencritic',
        source_type: 'critic',
        score: {
          raw: 70,
          normalized_100: 70
        },
        date: ISODate('2018-09-04T00:00:00.000Z'),
        text: "Insomniac IS doing a lot of things right with Spider-Man. The superhero feeling is perfect, and fans of Spider-Man will find plenty of references to the universe. But the game lacks something that is difficult to pinpoint. Not many of its ridiculous amount of side missions feel unique, and the main story lacks tension. Spider-Man is a beautiful, charming and creative game, but it's also repetitive and too ambitious for its own good.",
        author: '',
        publication_name: 'M3',
        platform: 'PlayStation 4'
      },
      {
        review_id: ObjectId('6b05c51fa0a92247708e819a'),
        bucket: 'critic_medium',
        source: 'opencritic',
        source_type: 'critic',
        score: {
          raw: 70,
          normalized_100: 70
        },
        date: ISODate('2018-09-04T00:00:00.000Z'),
        text: 'The best Spider-Man game ever made… but only just, since it fails to move the superhero video game genre forward in any important way.',
        author: '',
        publication_name: 'Metro GameCentral',
        platform: 'PlayStation 4'
      },
      {
        review_id: ObjectId('6b05c51fa0a92247708e812b'),
        bucket: 'critic_high',
        source: 'opencritic',
        source_type: 'critic',
        score: {
          raw: 100,
          normalized_100: 100
        },
        date: ISODate('2018-09-04T00:00:00.000Z'),
        text: 'I can’t stop thinking about this game. If I’m not playing it, I want to be. The web-slinging is brilliant, the combat is deceptively deep and diverse, and there are a million things to do. The story is emotional, resonant, and teases fans of the series in countless ways. It’s one of the best looking games of the year, and honestly, one of the best games I’ve ever played, full stop.',
        author: '',
        publication_name: 'COGconnected',
        platform: 'PlayStation 4'
      },
      {
        review_id: ObjectId('6b05c51fa0a92247708e812c'),
        bucket: 'critic_high',
        source: 'opencritic',
        source_type: 'critic',
        score: {
          raw: 100,
          normalized_100: 100
        },
        date: ISODate('2018-09-04T00:00:00.000Z'),
        text: 'It’s hard to fault Marvel’s Spider-Man in a lot of areas as Insomniac has taken their game to the next level. As a developer, they have gone from strength to strength and Spider-Man is a culmination of their past hits. There’s a stunning verticality that compliments the game’s watertight mechanics and, despite the literal boundaries, still makes the city seem boundless. If you’re a Marvel die-hard, there’s enough fanfare here to sink a ship as Spider-Man emerges as the new gold standard. Spider-Man is, without question, the best superhero game ever.',
        author: '',
        publication_name: 'Press Start Australia',
        platform: 'PlayStation 4'
      }
    ],
    steam_users: []
  }
}
```

Nota: Il gioco "Marvel's Spiderman" presenta 4 recensioni critiche selezionate da OpenCritic e nessuna recensione Steam eleggibile secondo i criteri di preprocessing. Gli array possono contenere un numero di elementi inferiore ai limiti massimi stabiliti.

## 3. Validazione (max 100 parole)
Per ogni collezione, spiegare i vincoli imposti nel validatore e il motivo di ciascuno, ad esempio, quale errore nei dati previene. Indicare anche un vincolo che si è deciso di non imporre, e perché.
Esempio di inserimento rifiutato: [file] → [regola violata] → [messaggio d'errore]
Vincolo NON imposto e motivo:


## 4. CRUD (max 80 parole)

| Operazione | File | OP di riferimento (sezione 1) |
|------------|------|-------------------|
| Create (inserimento speedrun e recensione) | `crud/01_create.js` | OP6 |
| Read (lettura Top 10 e scheda gioco con subset) | `crud/02_read.js` | OP1, OP2 |
| Update (`$push`/`$sort`/`$slice` + `upsert` leaderboard) | `crud/03_update.js` | OP6 |
| Delete (`$pull` su array annidato e riallineamento) | `crud/04_delete.js` | OP1, OP6 |
**Dublicazione dei dati**
I dati son stati duplicati in più punti:
1. Recensioni in `games` (`reviews.critics` e `reviews.steam.users`) perché qunado un utente apre la shceda di un gioco trova subito la usa anteprima con una semplice operazione ì, evitando `join`:
	- Il dato originale si trova nella collezione `reviews` che contiene tutte le recensioni complete;
	- Il dato suplicato si trova in `games` in cui si trova un sottoinsime i massimo 12 recensioni divise per `critic` o `user`;
2. Contatori e metriche aggregate :
	- Il dato originale si trova nelle singole recensioni presenti in `reviews`;
	- Il dato duplicato sono i titoli totali inella shceda di gioco `games`;
3. Metadati di gioco dentro `speedruns` e `leaderboards` usato prinicpalemnte per gestire le relazioni tra collezioni:
	- Il dato originale si trova in `games`
	- Il dato duplicato si trova invece nei campi delle `speedruns` e `leaderboards`

**Mantenere la coereneza quando cambiano i dati:** All'aggiunta di una nuova recensione o di una run, lo script esegue una seuqnza *atomica* su tutte le collezioni coinvolte.
Se una recensione in `games` viene modificata o elimincata il docuemnto in `reviews` viene aggiornato. 
Nel caosi un cui si parla di collezioni molto grandi come `leaderboards`, in cui un nuovo record o la rimozione potrebbe alterare le posizioni della classifica, non coniene ricalcoalre le run per ogni lettura effettutata ma si adotta una stretegia mista:
- **write-through** per i record, ciioè se una nuova run viene inserita in `speedruns` e batte il tempo attuale in `leaderboards`, si esegue un `upsert` sullla collezione aggiornando il podio;
- **ricalcolo periodico** in caso di delete di una run che si trova in top 10, uno script di manutenzione ricalolca la classifica leggendo da `speedruns` per garantire la consistenza finale.

**Coerenza dei dati duplicati:**
L'inserimento o la rimozione di una speedrun in `speedruns` viene propagata atomicamente su `leaderboards` aggiornando `total_runs` (`$inc`) e l'array annidato `top_runs` tramite `$push` (con `$sort` e `$slice: 10`) o `$pull`. Analogamente, la creazione o cancellazione di una recensione in `reviews` aggiorna i contatori aggregati e il *Subset Pattern* `games.reviews.steam_users` (`$push` con `$slice: -6` o `$pull`), impedendo disallineamenti e crescita illimitata degli array.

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
