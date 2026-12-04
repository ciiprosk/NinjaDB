# Workload MongoDB aggiornato

Questo documento raccoglie le operazioni MongoDB proposte per il progetto di
analisi di mercato dei videogiochi. Il workload è pensato per essere
concretamente implementabile con i dati raccolti e per motivare modellazione,
validazione, CRUD, indici e aggregation nella relazione.

Le collezioni fisiche nel database locale sono `games`, `giochi`, `recensioni`
e `speedrun`; `gioco_merged` è la materializzazione per ID IGDB. In questo
nome logico `reviews` indica i record classificati nella collezione fisica
`recensioni`; `speedruns` indica la collezione fisica `speedrun`. Le operazioni
sulle speedrun sono ancora proposte: nessuna run ha `game_join_key`
(0 su 5.001.253) e non esiste ancora `leaderboards`.

## Assunzioni sul modello

- `games` contiene le schede sorgente; `_id` coincide con `join_key` e
  `igdb_id` è un intero. La collezione derivata `gioco_merged` consolida i
  dati per ID IGDB usando `games.igdb_id = giochi.id` (il file sorgente si
  chiama `igdb_clean.json`). Un ID IGDB condiviso non basta da solo a
  stabilire che due release siano la stessa entità di mercato.
- `speedrun` contiene una run per documento. Nel file attuale `game_id` è un
  ID Speedrun.com testuale e non coincide con `games.igdb_id` né con
  `games.join_key`. Conservare `_id` e `game_id` originali e aggiungere
  `game_join_key` solo dopo una mappa verificata verso `games`.
- Il file `speedruns_clean.json` non contiene un campo di verifica. Usare
  `verification_status: "verified"` nelle query solo se lo script sorgente o
  una fonte autorevole dimostrano che le run sono verificate. Altrimenti
  descrivere le query come analisi delle run presenti nel dataset.
- `recensioni` contiene il corpus delle recensioni classificate, collegate con
  `recensioni.game.join_key = games.join_key`; nel dataset attuale
  `games.join_key` coincide con `games._id`. I testi restano nella collezione
  `recensioni`, non vengono incorporati tutti in `games`.
- I tempi speedrun usano `primary_time_s` (secondi); i tempi HLTB, come
  `hltb.comp_main_med`, sono anch'essi secondi. Le date sorgente sono stringhe,
  mentre le date di `reviews.jsonl` vengono importate come BSON Date.
- `leaderboards` è una collezione derivata proposta per le top 10: un documento
  per coppia `game_join_key`/`category_id`, con un array `top_runs` limitato a
  dieci elementi. Lo storico completo resta in `speedrun`.
- La classificazione `steam_indie_tag` in `recensioni` identifica la coorte
  raccolta tramite tag Steam, non una definizione universale di gioco indie.
  Una classificazione vuota non equivale a "non indie".

## Esito del controllo integrale di `games.json` e `igdb_clean.json`

Entrambi i file sono stati letti in streaming fino alla fine: gli array JSON e
tutti i record erano sintatticamente leggibili.

- `igdb_clean.json` (collezione fisica `giochi`): 386.555 record; `id` è un
  intero ed è univoco. Il
  `join_key` non è univoco (24.705 occorrenze oltre la prima), quindi non è una
  chiave sicura per l'unione.
- `games.json`: 770.874 record; `_id` coincide con `join_key` ed è univoco.
  652.300 record hanno `igdb_id`, 118.574 non ce l'hanno; 38 degli ID presenti
  non trovano corrispondenza in IGDB.
- I 652.300 record con `igdb_id` si riferiscono a 382.721 ID distinti: 269.579
  ID sono presenti in due documenti. Le coppie hanno lo stesso titolo
  normalizzato e spesso chiavi diverse per suffisso d'anno o accenti. La
  collezione derivata `gioco_merged` sceglie intenzionalmente `igdb_id` come
  unità: accorpa tali righe senza modificare `games` e conserva le chiavi
  sorgente per le recensioni. Questo modello non va usato per analisi a livello
  di release, perché ID e titolo non distinguono sempre remake o versioni
  commerciali. *Ocarina of Time* resta distinguibile perché le due release
  hanno ID IGDB diversi.
- In molte coppie un documento contiene metriche e l'altro ne contiene altre o
  non ne contiene. Alcuni valori non coincidono: non sommare conteggi e non
  sovrascrivere automaticamente un valore non nullo.
- Tra i record collegati per ID, 106 titoli non coincidono neppure dopo una
  normalizzazione semplice; 1.639 coppie di date di uscita differiscono.
  Questi casi vanno controllati o trattati mantenendo la provenienza del dato.
- Campi come sviluppatori, generi, piattaforme e personaggi differiscono fra i
  due file. Non sovrascrivere né unire indiscriminatamente gli array: scegliere
  una fonte per ogni campo in base alla domanda analitica.
- Raggruppando provvisoriamente tutti i record con lo stesso `igdb_id` e
  tenendo separati quelli senza ID si ottengono 501.295 gruppi. È solo uno
  scenario di deduplicazione, non il numero definitivo di prodotti/release.
  Dopo una coalescenza dei soli valori mancanti, i campi richiesti risultano
  presenti insieme in circa 17.712 gruppi per OP2 e 11.110 per OP4. Sono stime
  di copertura, non risultati di una pipeline finale.

### Strategia consigliata per l'aggregazione

1. Per `gioco_merged`, l'unità è l'ID IGDB: tutte le righe `games` con lo
   stesso `igdb_id` confluiscono in un documento. Per analisi a livello di
   prodotto o release Steam, usare invece un identificativo specifico della
   release o le schede originali `games`; IGDB da solo non distingue sempre
   remake e versioni commerciali.
2. Nella coalescenza, usare i valori non vuoti delle righe associate,
   campo per campo. Se un campo contiene valori discordanti, applicare una
   precedenza deterministica basata sulla completezza della riga; non sommare
   score, conteggi HLTB o recensioni duplicate. Conservare tutte le
   `games.join_key` originali come alias per rimappare le recensioni.
3. Unire i metadati IGDB usando l'ID intero. Mantenere `giochi` come fonte
   per nome, data, generi, piattaforme e altri array IGDB; non fondere gli
   array descrittivi delle due fonti indiscriminatamente.
4. Tenere separati i 118.574 record senza `igdb_id` e i 38 ID senza
   corrispondenza IGDB finché non sono riconciliati. Non collegarli per sola
   uguaglianza di titolo o `join_key`.
5. Prima di cambiare `_id` o la chiave dei giochi, rimappare i riferimenti di
   `recensioni` e progettare separatamente il collegamento degli ID
   Speedrun.com.

## Controllo integrale di `reviews.json`

- Il file contiene 5.702.092 documenti e 109.569 `join_key` distinti. I testi
  sono in `quote` per Metacritic/OpenCritic e in `review_text` per Steam; le
  recensioni vanno mantenute separate dai documenti dei giochi.
- Le fonti sono `metacritic_users` (2.263.214), `metacritic_user`
  (1.131.572), `metacritic_critic` (526.297), `opencritic` (1.048.698) e
  `steam` (732.311). Nell'export MongoDB le due fonti Metacritic utente sono
  normalizzate in `source: "metacritic"` e `source_type: "user"`.
- I documenti Steam hanno `join_key`, `review_text`, `voted_up` e
  `playtime_forever_hours`; quest'ultimo è nullo in tutti i 732.311 record
  esaminati e può essere escluso dal modello se non
  viene valorizzato. Gli altri tipi di recensione usano campi quali `score`,
  `quote`, `date`, `author` e `publication_name`; i validatori devono
  considerare questa differenza per fonte.
- Nel file sorgente non risultano campi top-level per Steam AppID o classificazione
  indie. `source: "steam"` identifica la fonte della recensione, non che il
  gioco sia indie. Per selezionare il campione indie serve quindi una lista
  esterna di AppID o una tabella di mapping verso i giochi.
- Le quote possono arrivare a 9.000 caratteri: conservarle nella collezione
  `recensioni`, non incorporarle tutte nel documento di gioco.

## Controllo integrale di `steam_indie_raw.json`

- Il file contiene 52.782 AppID numerici univoci; la chiave esterna coincide
  sempre con il campo `appid` interno. 52.647 record hanno metriche disponibili,
  mentre 135 hanno `matched: false`.
- Le metriche `total_positive` e `total_negative` sommano a `total_reviews` in
  tutti i 52.647 record con dati. `reviews_text` contiene al massimo 15 testi
  per AppID; in 7.299 record la lista è vuota.
- Il file non conserva un campo con i tag che dimostri l'appartenenza alla
  categoria indie. Il campione è stato raccolto tramite il tag Steam "Indie":
  documentare questo criterio e la data di estrazione, senza presentarlo come
  una definizione assoluta di gioco indie. Tra i primi record compaiono PUBG:
  BATTLEGROUNDS e Wallpaper Engine, da controllare come possibili falsi positivi
  o casi particolari del tag.
- Un confronto preliminare dei nomi normalizzati con `games.title` trova
  candidati per 51.155 AppID; 1.627 non hanno corrispondenza. Per 4.081 AppID
  il nome corrisponde a record associati a più ID IGDB. Il titolo è quindi
  utile per proporre una mappa, ma non basta per scegliere automaticamente un
  `join_key`.
- Usare l'AppID come identificativo stabile del prodotto Steam e conservare un
  mapping esplicito verso l'entità/release in `games` e, quando verificato,
  verso `igdb_id`. Non confondere `matched: true` con la classificazione indie.

### Preparazione dei dati

Lo script [prepare_steam_indie.py](./prepare_steam_indie.py) crea, senza
modificare le sorgenti, `steam_products.jsonl` e
`steam_appid_mapping_candidates.csv` nella cartella
`DMS_project/steam_indie_prepared`:

```powershell
py .\DMS_project\prepare_steam_indie.py
```

Il CSV propone candidati tramite titolo normalizzato. Se tutti i record
candidati hanno lo stesso `igdb_id` non nullo, lo script collega
automaticamente il prodotto Steam a quell'ID e conserva i `join_key` candidati
in `igdb_link.candidate_join_keys`. Questo collega il prodotto al livello IGDB,
ma non sceglie una specifica release o un `join_key`. Gli altri casi restano
indicati in `igdb_link_status` per un eventuale controllo. Nel dataset attuale
37.343 AppID soddisfano questo criterio conservativo.

Per collegare un prodotto a uno specifico record/release in `games`, compilare
`approved_join_key` solo quando la corrispondenza è stata verificata. Quindi
rigenerare i prodotti:

```powershell
py .\DMS_project\prepare_steam_indie.py --mapping-csv .\DMS_project\steam_indie_prepared\steam_appid_mapping_candidates.csv
```

L'associazione automatica a `igdb_id` non aggiunge l'AppID alle recensioni:
per arricchire recensioni testuali serve uno specifico `join_key` approvato.
Solo dopo averlo verificato, si può generare una copia delle recensioni:

```powershell
py .\DMS_project\prepare_steam_indie.py --mapping-csv .\DMS_project\steam_indie_prepared\steam_appid_mapping_candidates.csv --enrich-reviews
```

L'ultima opzione copia l'intero archivio delle recensioni (diversi GB);
eseguirla solo dopo aver verificato lo spazio disponibile. Le recensioni
Metacritic/OpenCritic restano invariate.

## Tabella del workload

| ID | Operazione | Tipo | Frequenza stimata | Filtri / ordinamento principali |
|---|---|---|---|---|
| OP1 | Recuperare le migliori 10 speedrun di un gioco per categoria | R | Alta | `game_join_key`, `category_id`; `primary_time_s` crescente |
| OP2 | Classificare i giochi e individuare divergenze tra critica e utenti | R | Alta | Minimo di voti; differenza fra metascore e userscore |
| OP3 | Misurare l'attività speedrun per gioco e confrontarla con HLTB e score | R | Bassa | Run e runner distinti per gioco/categoria; join con `games` |
| OP4 | Individuare giochi di qualità con molto backlog e poche recensioni OpenCritic | R | Bassa | `hltb.count_backlog`, score e `opencritic.reviews_count` |
| OP5 | Confrontare qualità ed engagement per sviluppatore o saga | R | Bassa | `$unwind` su `developers` o `collections`; minimo di giochi per gruppo |
| OP6 | Inserire una nuova run e aggiornare la leaderboard limitata | W | Media | ID sorgente univoco; `game_join_key`, categoria e tempo |

Le frequenze sono stime del workload previsto, non conteggi osservati. Vanno
motivate nella relazione rispetto all'uso ipotizzato dell'applicazione.

Il workload usa score e metriche di engagement come indicatori disponibili:
non contiene dati di vendita e non consente di stimare direttamente ricavi o
quote di mercato. Le soglie riportate nei comandi seguenti sono esempi da
ricalibrare dopo aver misurato distribuzione e copertura dei campi.

### Prerequisito comune alle operazioni sulle speedrun

Nel file attuale `speedruns_clean.json` sono presenti `_id`, `game_id`,
`category_id`, `player_id`, `primary_time_s`, `video_url`, `date`,
`platform_id`, `emulated` e `region_id`. `game_id` è l'ID del gioco su
Speedrun.com; `game_join_key` non è presente e deve essere aggiunto solo dopo
una mappatura verificata verso `games.join_key`.

Anche `verification_status` non è presente. Se la fonte dimostra che tutte le
run importate sono verificate, documentare tale filtro; altrimenti non
aggiungere artificialmente lo stato e descrivere OP1/OP3/OP6 come operazioni
sulle run presenti nel dataset. I comandi che filtrano
`verification_status: "verified"` sono quindi condizionati alla verifica della
provenienza.

Per la scrittura OP6 si propone una collezione `leaderboards`, con un documento
per coppia gioco/categoria e al massimo dieci run in `top_runs`. La collezione
`speedrun` mantiene invece lo storico. Il collegamento canonico alla scheda è
`speedrun.game_join_key = games.join_key`; conservare sempre l'ID sorgente
`speedrun.game_id`.

---

## OP1 — Migliori speedrun per gioco e categoria

**Domanda:** quali sono le dieci run più veloci per un gioco e una categoria?

**Scopo:** fornire una leaderboard consultabile quando si apre la pagina di un
gioco. È una lettura selettiva e frequente: filtra una coppia gioco/categoria
e restituisce al massimo dieci risultati ordinati per tempo.

**Dati necessari:** `game_join_key`, `category_id`, `primary_time_s`,
`player_id` e, se disponibili, data e video. `game_join_key` deve provenire
dalla mappa verificata Speedrun.com→`games`. Filtrare le run verificate solo
se lo stato è supportato dalla provenienza dei dati.

**Query sullo storico:** dopo aver aggiunto `game_join_key` alla collezione
derivata `speedrun`, la lettura può essere eseguita direttamente sullo
storico:

```javascript
const filter = {
  game_join_key: "CHIAVE_GIOCO",
  category_id: "ID_CATEGORIA"
};
// Aggiungere solo se la verifica delle run è documentata:
// filter.verification_status = "verified";

db.speedrun.find(filter)
  .sort({ primary_time_s: 1 })
  .limit(10);
```

**Lettura della leaderboard materializzata:** se OP6 mantiene `leaderboards`,
la lettura frequente può invece recuperare il documento già ordinato:

```javascript
db.leaderboards.findOne(
  { game_join_key: "CHIAVE_GIOCO", category_id: "ID_CATEGORIA" },
  { _id: 0, game_join_key: 1, category_id: 1, top_runs: 1 }
);
```

In questo caso `top_runs` viene mantenuto in ordine crescente per
`primary_time_s` e limitato a dieci elementi. Il risultato è vuoto se non
esiste una leaderboard per quella coppia.

**Indici candidati:** per lo storico,
`{ game_join_key: 1, category_id: 1, primary_time_s: 1 }`; aggiungere
`verification_status` solo se quel campo è realmente disponibile e filtrato.
Per `leaderboards`, indice univoco
`{ game_join_key: 1, category_id: 1 }`. Confrontare le due letture con
`explain("executionStats")`.

## OP2 — Score e divergenza tra critica e utenti

**Domanda:** quali giochi hanno score alti e quali mostrano una differenza
marcata tra critica e utenti?

**Scopo:** confrontare la ricezione critica e quella degli utenti, evitando
che giochi con pochissimi voti dominino la classifica.

**Dati necessari:** `metacritic.metascore`,
`metacritic.metascore_count`, `metacritic.userscore` e
`metacritic.userscore_count` in `games`. Prima di sottrarre gli score,
verificare che siano sulla stessa scala.

**Query di esempio:** le soglie qui sotto sono illustrative; scegliere i
valori definitivi osservando i dati reali.

```javascript
const MIN_CRITIC_VOTES = 50;
const MIN_USER_VOTES = 50;

db.games.aggregate([
  {
    $match: {
      "metacritic.metascore": { $type: "number" },
      "metacritic.userscore": { $type: "number" },
      "metacritic.metascore_count": { $gte: MIN_CRITIC_VOTES },
      "metacritic.userscore_count": { $gte: MIN_USER_VOTES }
    }
  },
  {
    $set: {
      score_gap: {
        $abs: {
          $subtract: [
            "$metacritic.metascore",
            "$metacritic.userscore"
          ]
        }
      }
    }
  },
  { $sort: { score_gap: -1 } },
  { $limit: 20 },
  {
    $project: {
      title: 1,
      genres: 1,
      metascore: "$metacritic.metascore",
      userscore: "$metacritic.userscore",
      metascore_count: "$metacritic.metascore_count",
      userscore_count: "$metacritic.userscore_count",
      score_gap: 1
    }
  }
]);
```

Il `$match` esclude score mancanti e campioni troppo piccoli; `$set` calcola la
differenza assoluta; `$sort` e `$limit` restituiscono i primi venti. Per una
classifica di score alti, mantenere lo stesso filtro di affidabilità e ordinare
invece per `metacritic.metascore: -1`.

**Indici candidati:** valutare un indice sui conteggi usati nel `$match`, ad
esempio `{ "metacritic.metascore_count": 1,
"metacritic.userscore_count": 1 }`. Il campo calcolato `score_gap` non può
essere servito direttamente da un indice ordinario: misurare la pipeline con
`explain("executionStats")` prima e dopo l'indice.

**Limite interpretativo:** la differenza misura disaccordo, non ne spiega la
causa. OpenCritic e Steam possono essere analizzati a parte, senza sottrarre
score di fonti o scale non equivalenti.

## OP3 — Attività speedrun per gioco e confronto con le metriche

**Domanda:** quali giochi/categorie hanno più run e runner distinti, e come si
confrontano questi indicatori con HLTB e gli score disponibili?

**Scopo:** unire in un report periodico l'attività della community e il
contesto della scheda gioco. Il numero di run e di runner è un proxy di
attività, non una misura di vendite o utenti attivi complessivi.

**Dati necessari:** `game_join_key` aggiunto dopo il mapping,
`category_id`, `player_id`, `primary_time_s` e le metriche `games.hltb` e
`games.metacritic`. Raggruppare prima le run; eseguire il `$lookup` su `games`
solo dopo l'aggregazione.

```javascript
const match = {
  game_join_key: { $type: "string" },
  category_id: { $type: "string" },
  player_id: { $type: "string" },
  primary_time_s: { $type: "number" }
};
// Aggiungere solo se supportato dalla provenienza:
// match.verification_status = "verified";

db.speedrun.aggregate([
  { $match: match },
  {
    $group: {
      _id: {
        game: "$game_join_key",
        category: "$category_id",
        player: "$player_id"
      },
      runs_by_player: { $sum: 1 },
      best_time_by_player: { $min: "$primary_time_s" }
    }
  },
  {
    $group: {
      _id: { game: "$_id.game", category: "$_id.category" },
      run_count: { $sum: "$runs_by_player" },
      distinct_players: { $sum: 1 },
      best_time_s: { $min: "$best_time_by_player" }
    }
  },
  {
    $lookup: {
      from: "games",
      localField: "_id.game",
      foreignField: "join_key",
      as: "game"
    }
  },
  { $unwind: "$game" },
  {
    $set: {
      best_vs_hltb_ratio: {
        $cond: [
          {
            $and: [
              { $isNumber: "$game.hltb.comp_main_med" },
              { $gt: ["$game.hltb.comp_main_med", 0] }
            ]
          },
          { $divide: ["$best_time_s", "$game.hltb.comp_main_med"] },
          null
        ]
      }
    }
  },
  {
    $project: {
      _id: 0,
      game_join_key: "$_id.game",
      category_id: "$_id.category",
      title: "$game.title",
      run_count: 1,
      distinct_players: 1,
      best_time_s: 1,
      hltb_main_median_s: "$game.hltb.comp_main_med",
      best_vs_hltb_ratio: 1,
      metascore: "$game.metacritic.metascore",
      userscore: "$game.metacritic.userscore"
    }
  },
  { $sort: { run_count: -1 } }
], { allowDiskUse: true });
```

Il primo `$group` produce una riga per giocatore e coppia gioco/categoria; il
secondo somma le run e conta i giocatori distinti senza costruire un array
potenzialmente molto grande. Il `$lookup` arricchisce solo il risultato
aggregato. `best_time_s` va confrontato all'interno della categoria: categorie
diverse possono avere regole e obiettivi diversi.

**Indice candidato:** `{ game_join_key: 1, category_id: 1, player_id: 1 }`;
se si applica un filtro di verifica attendibile, includerlo secondo il piano
della query. Poiché l'aggregation può leggere gran parte dello storico, l'indice
potrebbe non ridurre molto il lavoro: misurare con `explain`.

**Limite:** il file corrente non ha `game_join_key`. Senza la mappa, si può
raggruppare soltanto per `game_id` Speedrun.com e non confrontare correttamente
il risultato con `games`.

## OP4 — Giochi di qualità con domanda latente

**Domanda:** quali giochi hanno molto backlog, una valutazione critica
abbastanza alta e poche recensioni OpenCritic?

**Interpretazione:** è una ricerca di possibile interesse latente, non una
misura diretta di vendite, ricavi o domanda. `hltb.count_backlog`,
`metacritic.metascore` e `opencritic.reviews_count` sono proxy con significati
diversi.

```javascript
const BACKLOG_MIN = 1000;       // esempio da ricalibrare sui percentili
const MIN_METASCORE = 75;       // soglia di qualità iniziale
const MIN_METASCORE_VOTES = 20; // evita score con pochissimi voti
const MAX_OPENCRITIC_REVIEWS = 50;

db.games.aggregate([
  {
    $match: {
      "hltb.count_backlog": { $gte: BACKLOG_MIN },
      "metacritic.metascore": { $gte: MIN_METASCORE },
      "metacritic.metascore_count": { $gte: MIN_METASCORE_VOTES },
      "opencritic.reviews_count": { $lte: MAX_OPENCRITIC_REVIEWS }
    }
  },
  { $sort: { "hltb.count_backlog": -1 } },
  { $limit: 20 },
  {
    $project: {
      title: 1,
      genres: 1,
      backlog: "$hltb.count_backlog",
      metascore: "$metacritic.metascore",
      metascore_votes: "$metacritic.metascore_count",
      opencritic_reviews: "$opencritic.reviews_count"
    }
  }
]);
```

Il `$match` seleziona giochi con metriche disponibili e soglie coerenti; il
risultato viene ordinato per backlog e limitato. Se la domanda scelta è invece
"pochi voti utenti Metacritic", sostituire `opencritic.reviews_count` con
`metacritic.userscore_count` e aggiornare la formulazione: i due conteggi non
sono intercambiabili.

**Indice candidato:** valutare un indice sui campi di filtro più selettivi,
ad esempio `hltb.count_backlog` e `metacritic.metascore`. Le soglie di range
possono limitare l'efficacia di un indice composto; verificare il piano con
`explain("executionStats")`.

## OP5 — Qualità ed engagement per sviluppatore o saga

**Domanda:** quali sviluppatori o collezioni/saghe hanno più giochi con score
alto e quale score medio ottengono?

**Scopo:** descrivere associazioni tra catalogo e ricezione/engagement. In
assenza di vendite, "successo" significa score medio o metriche di engagement,
non ricavi.

**Dati necessari:** `games.developers` oppure `games.collections`,
`games.metacritic.metascore` e, come indicatore aggiuntivo, `games.hltb.count_total`.
Applicare un numero minimo di giochi per gruppo. Nell'esempio si usa almeno
cinque schede per sviluppatore; per le collezioni la soglia va scelta in base
alla copertura.

**Query per sviluppatore:**

```javascript
const MIN_GAMES = 5;

db.games.aggregate([
  { $match: { "metacritic.metascore": { $type: "number" } } },
  { $unwind: "$developers" },
  {
    $group: {
      _id: "$developers",
      game_count: { $sum: 1 },
      avg_metascore: { $avg: "$metacritic.metascore" },
      avg_hltb_count: { $avg: "$hltb.count_total" }
    }
  },
  { $match: { game_count: { $gte: MIN_GAMES } } },
  { $sort: { avg_metascore: -1 } },
  { $limit: 20 },
  {
    $project: {
      _id: 0,
      developer: "$_id",
      game_count: 1,
      avg_metascore: 1,
      avg_hltb_count: 1
    }
  }
]);
```

Per analizzare le collezioni, sostituire `"$developers"` con `"$collections"`
nel `$unwind` e nel `$group`, e usare una soglia minima motivata. Le
`franchises` sono in `giochi`; per usarle serve un `$lookup` su
`games.igdb_id = giochi.id`. Scegliere se l'unità è la scheda `games` o il
gioco IGDB in `gioco_merged`: `igdb_id` può ripetersi e contare tutte le
schede può pesare più volte varianti/remake.

**Indice candidato:** `$unwind` e `$group` possono leggere gran parte del
catalogo, quindi un indice potrebbe non migliorare l'aggregation. Misurare
prima con `explain("executionStats")`; non creare un indice multikey senza
verificare che riduca il lavoro.

## OP6 — Inserire una run e aggiornare la leaderboard

**Domanda:** come registrare una nuova run accettata e mantenere aggiornata la
top 10 per gioco/categoria?

**Prerequisito:** l'applicazione deve validare la provenienza della run, il
gioco mappato e il tempo. Se la traccia richiede run verificate, accettarle
solo dopo aver stabilito una fonte affidabile per la verifica; il file attuale
non contiene lo stato.

Conservare il documento completo nello storico e inserire nella leaderboard
solo i campi necessari alla lettura. Il codice seguente mostra la forma
MongoDB: i valori `run` devono essere validati dall'applicazione.

```javascript
const run = {
  _id: "ID_RUN_SPEEDRUN_COM",
  game_id: "ID_GIOCO_SPEEDRUN_COM",
  game_join_key: "CHIAVE_GIOCO_MAPPATA",
  category_id: "ID_CATEGORIA",
  player_id: "ID_RUNNER",
  primary_time_s: 123.45,
  date: "2026-01-15",
  video_url: null
};

const insertResult = db.speedrun.updateOne(
  { _id: run._id },
  {
    $setOnInsert: {
      game_id: run.game_id,
      game_join_key: run.game_join_key,
      category_id: run.category_id,
      player_id: run.player_id,
      primary_time_s: run.primary_time_s,
      date: run.date,
      video_url: run.video_url
    }
  },
  { upsert: true }
);

if (insertResult.upsertedCount === 1) {
  db.leaderboards.updateOne(
    {
      game_join_key: run.game_join_key,
      category_id: run.category_id
    },
    {
      $push: {
        top_runs: {
          $each: [{
            run_id: run._id,
            player_id: run.player_id,
            primary_time_s: run.primary_time_s,
            date: run.date,
            video_url: run.video_url
          }],
          $sort: { primary_time_s: 1 },
          $slice: 10
        }
      }
    },
    { upsert: true }
  );
}
```

`$setOnInsert` usa l'ID sorgente come chiave univoca e non sovrascrive una run
già acquisita; `$push` con `$sort`/`$slice` mantiene al massimo dieci risultati
ordinati. Se le due scritture devono essere atomiche, usare una transazione
MongoDB nell'ambiente supportato. Prevedere anche una procedura di controllo e
ricostruzione della leaderboard se il processo si interrompe tra le scritture.

**Indici:** `_id` univoco su `speedrun` è creato automaticamente; creare
l'indice univoco
`{ game_join_key: 1, category_id: 1 }` su `leaderboards`. Questo evita più
leaderboard per la stessa coppia e supporta la lettura OP1.

```javascript
db.leaderboards.createIndex(
  { game_join_key: 1, category_id: 1 },
  { unique: true }
);
```

## Conservazione dei testi delle recensioni

È utile conservare i testi delle recensioni disponibili, ma **separati dalle
schede dei giochi**:

- mantenere in `recensioni` un documento per recensione con `game.join_key`,
  `source`, `score`, autore e/o pubblicazione, data e testo (`text`), oltre
  all'ID sorgente se disponibile;
- tenere in `games` solo metriche aggregate e, se serve alle letture frequenti,
  un sottoinsieme piccolo e limitato di recensioni;
- non incorporare tutte le recensioni nel documento `games`: il numero può
  crescere e i testi lunghi aumentano la dimensione dei documenti e il costo
  delle letture che non usano le recensioni;
- conservare i testi non significa che le OP attuali li analizzino
  automaticamente. OP2 usa gli score; un'analisi del contenuto o del sentiment
  sarebbe una domanda aggiuntiva da giustificare e implementare.

In questo modo i testi restano disponibili per eventuali approfondimenti
qualitativi, mentre le operazioni di mercato basate su metriche non devono
caricare l'intero archivio testuale.

### Generazione del corpus nella collezione `recensioni`

Lo script `prepare_reviews_mongodb.py` trasforma `reviews.json` in JSON Lines,
con un documento MongoDB per recensione, arricchito con genere IGDB, coorte e
AppID Steam quando il collegamento è sufficientemente affidabile. I file grezzi
non vengono modificati. Dalla cartella principale del workspace, che contiene
`DMS_project`, si esegue:

```powershell
py -B .\DMS_project\prepare_reviews_mongodb.py
```

Il file predefinito è
`DMS_project/mongodb_ready/reviews.jsonl`. È un JSONL in Extended JSON, quindi
va importato senza `--jsonArray`:

```powershell
mongoimport --db NOME_DATABASE --collection recensioni --file .\DMS_project\mongodb_ready\reviews.jsonl
```

Prima dell'esecuzione completa, verificare di avere spazio sufficiente: la
sorgente contiene oltre 5,7 milioni di documenti e l'output può essere molto
grande. Lo script stampa il numero di recensioni, i collegamenti riusciti e i
conteggi per fonte.

Nel documento generato:

- `source` e `source_type` distinguono Metacritic utente/critico, OpenCritic
  critico e Steam utente; `source_original` conserva il valore di origine;
- `score.raw` conserva lo score originale e `score.normalized_100` è valorizzato
  quando la scala è convertibile con sicurezza. Per Steam, `voted_up` resta una
  raccomandazione booleana e non viene convertita in voto numerico;
- `date` è una data BSON in Extended JSON se il valore è valido; altrimenti il
  valore originale viene conservato in `date_raw`;
- `game.genres` viene letto da `games.json`, con fallback a IGDB, e
  `game.game_type` può contenere `steam_indie_tag` e/o `critic_selected`.
  L'array vuoto significa che non è stata trovata una classificazione, non che
  il gioco sia certamente non indie;
- `game.steam_appid` viene valorizzato solo con un titolo normalizzato univoco
  e un AppID non ambiguo. Gli stati di match sono esposti nei campi
  `steam_appid_match_status` e `game_type_match_status`.

Le recensioni campione incorporate nei file Steam grezzi non vengono unite a
`reviews.json`: si evita così di duplicare recensioni già presenti nel corpus.
I collegamenti con Speedrun.com non sono inclusi, perché richiedono una mappa
separata e verificata verso il gioco canonico.

### Pulizia conservativa della collezione importata

`queries/clean_reviews.js` mostra prima i conteggi dei campi rimovibili e non
modifica la collezione finché `APPLY_CHANGES` resta `false`. Dopo aver
controllato l'anteprima, impostarlo a `true` e rilanciare lo script per
rimuovere il `playtime_forever_hours` nullo, `source_original` e `score.kind`
solo quando sono ridondanti rispetto ai campi normalizzati, e `score.raw` Steam
solo quando coincide con `voted_up`. Rimuove inoltre `game.genres` dopo aver
verificato che sia recuperabile da `games` o IGDB, `game.steam_appid` solo se
nullo e `game.steam_appid_match_status`; conserva gli AppID valorizzati. La
pulizia non tocca `game.join_key`, `game.igdb_id`, `game.game_type` né
`game.game_type_match_status`; un array `game_type` vuoto o mancante resta non
classificato, non equivale a "non-indie".

## Verifiche da fare prima di fissare la versione finale

- Nel campione `speedruns_clean.json` non compare un campo di stato: verificare
  nello script che lo ha generato che le run non verificate siano state
  filtrate prima di chiamarle "verificate".
- Controllare i nomi, i tipi e la copertura effettiva dei campi usati nelle sei
  operazioni.
- Verificare la scala degli score e che sia confrontabile prima di calcolare
  differenze.
- Stabilire soglie motivate per OP2 e OP4 osservando i dati reali; definire il
  numero minimo di giochi per gruppo in OP5.
- Verificare la qualità del collegamento fra IGDB, recensioni e Speedrun.com.
- Verificare se il dataset speedrun contiene soltanto run verificate; in caso
  contrario, non usare il termine "verificate" senza aggiungere una fonte di
  verifica attendibile.
- Misurare gli indici con `explain("executionStats")`; riportare i risultati
  osservati, non prestazioni attese.
- Allineare questi sei ID OP e le scelte di modellazione con le sezioni
  workload, Modellazione, CRUD, Indici e Query di `RELAZIONE.md`.
