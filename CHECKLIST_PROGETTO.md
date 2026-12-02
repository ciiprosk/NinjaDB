# Checklist del progetto MongoDB + Neo4j

Questa checklist riassume lo stato del progetto e le attività necessarie per
completare la traccia. Le attività segnate come completate riflettono quanto
realizzato o confermato dal gruppo; quelle non selezionate vanno chiuse prima
della consegna.

## Stato già raggiunto

- [x] Preparato `reviews.jsonl`: un documento per recensione, 5.702.092 righe.
- [x] Importata la collezione `reviews` in MongoDB, secondo quanto confermato
  dal gruppo.
- [x] Confermato dal gruppo che tutte le speedrun raccolte sono verificate.
- [x] Scelto il workload MongoDB di sei operazioni e documentato in
  `OPERAZIONI_MONGODB.md`.
- [x] Documentati gli schemi correnti in `SCHEMI_DATI_ATTUALI.md`.
- [x] Aggiunti esempi di query MongoDB al workload; la sintassi è stata
  controllata, ma le query non sono ancora state provate sul database.

## 1. Verificare le collezioni MongoDB

- [x] Verificare il numero di documenti importati in `reviews`:
  `db.reviews.countDocuments({})` deve restituire 5.702.092.
- [ ] Controllare alcuni documenti di `reviews`: `_id` come ObjectId, `date`
  come Date BSON, `game.join_key`, `source`, `score` e testo.
- [x] Verificare se sono già state importate anche `games`, `igdb_clean` e
  `speedruns`. Se mancano, importarle e controllare i conteggi attesi:
  `games` 770.874, `igdb_clean` 386.555, `speedruns` 5.001.253.
- [x] Per `games.json` e `igdb_clean.json`, convertire gli array grandi in
  JSONL con lettura in streaming prima dell'import; evitare importer Python che
  caricano l'intero file in memoria.
- [x] Conservare e descrivere gli script di import, generazione e
  preprocessing; documentare fonte, trasformazioni, scarti e assunzioni.
- [ ] Documentare che il file speedrun contiene solo run verificate secondo
  il processo di raccolta del gruppo. Il campo di verifica non è presente nei
  singoli documenti: la garanzia è quindi a livello della sorgente/collezione.
-  [x] Registrare i conteggi effettivi e gli eventuali errori di importazione.

## 2. Collegare Speedrun.com ai giochi

È il prerequisito principale per OP1, OP3 e OP6. In
`speedruns_clean.json`, `game_id` identifica un gioco Speedrun.com; non è un
`games.join_key`, un `igdb_clean.id` o uno Steam AppID.

- [ ] Recuperare o generare il catalogo dei giochi Speedrun.com con almeno
  `game_id` e nome del gioco.
- [ ] Creare una mappa verificata `Speedrun.com game_id` → `games.join_key`.
- [ ] Scegliere esplicitamente se l'entità di analisi è un gioco, una release
  o una versione. Non accorpare remake o release diverse solo perché hanno lo
  stesso `igdb_id` o un titolo simile.
- [ ] Conservare l'ID sorgente `game_id` e aggiungere `game_join_key` solo ai
  record mappati senza ambiguità.
- [ ] Lasciare irrisolti i casi dubbi e contabilizzare match esatti, ambigui e
  mancanti; non assegnare una chiave tramite solo fuzzy matching.
- [ ] Verificare manualmente un campione di collegamenti, inclusi i giochi con
  più release.

## 3. Finalizzare il workload e il modello MongoDB

- [ ] Usare un unico database applicativo MongoDB con collezioni separate
  (`games`, `reviews`, `speedruns`, `leaderboards`); mantenere Neo4j come
  database a grafo separato.
- [ ] Decidere se `igdb_clean` serve come collezione MongoDB per query/audit o
  se bastano i campi IGDB già incorporati in `games`.
- [ ] Riportare gli stessi sei ID OP e le stesse descrizioni in
  `RELAZIONE.md` e `OPERAZIONI_MONGODB.md`.
- [ ] Completare OP1: top 10 per `game_join_key` e `category_id`, ordinata per
  `primary_time_s`.
- [ ] Completare OP2: confronto Metacritic critica/utenti con soglie minime
  sui conteggi e scala verificata.
- [ ] Completare OP3: conteggio run e runner distinti per gioco/categoria,
  arricchito con HLTB e score.
- [ ] Completare OP4: backlog elevato, qualità minima e poche recensioni
  OpenCritic; fissare soglie motivate dalla distribuzione reale.
- [ ] Completare OP5: score/engagement per sviluppatore o saga/collezione,
  scegliendo l'unità di conteggio e un numero minimo di giochi per gruppo.
- [ ] Completare OP6: inserimento di una nuova run verificata e aggiornamento
  della top 10 senza duplicati.
- [ ] Decidere e implementare la struttura `leaderboards`: un documento per
  `game_join_key`/`category_id`, con al massimo dieci run in `top_runs`.
- [ ] Applicare il vincolo univoco sulla coppia
  `{ game_join_key, category_id }` in `leaderboards`.
- [ ] Per ogni relazione del dominio, documentare cardinalità, pattern scelto
  (embedding/referencing/ibrido), alternativa scartata con riferimento a un OP
  e comportamento al crescere dei dati, inclusi array illimitati e limite dei
  16 MB.
- [ ] Inserire un documento di esempio per ogni collezione significativa.
- [ ] Includere esempi CRUD per Create, Read, Update e Delete, scelti e motivati
  rispetto ai pattern del workload.
- [ ] Profilare i documenti reali e poi definire i validator `$jsonSchema` per
  tipi e campi essenziali, rispettando le differenze tra fonti e i valori
  legittimamente nulli. Provare inizialmente con `validationAction: "warn"`;
  passare a `"error"` dopo aver corretto l'ETL.
- [ ] Provare almeno un inserimento non valido per ogni schema rilevante,
  salvare il messaggio d'errore effettivo e motivare almeno un vincolo non
  imposto.

## 4. Eseguire query, indici e verifiche MongoDB

- [ ] Eseguire ogni query del workload sulle collezioni importate.
- [ ] In `queries/`, includere almeno tre query con operatori diversi e almeno
  tre pipeline di aggregation. Una pipeline deve avere almeno tre stage e
  una deve usare `$lookup` o `$unwind`; spiegare il ruolo di ogni stage e
  l'effetto del suo ordine.
- [ ] Sostituire le soglie d'esempio con soglie motivate da copertura e
  distribuzione dei dati.
- [ ] Misurare prima le query senza indici aggiuntivi; creare solo gli indici
  candidati utili alle query effettive, dopo aver controllato i duplicati
  prima di imporre vincoli univoci.
- [ ] Per ogni indice creato, salvare l'output completo di
  `explain("executionStats")` prima e dopo e riportare stage,
  `totalKeysExamined`, `totalDocsExamined`, `nReturned` e
  `executionTimeMillis`. Motivare l'ordine degli indici composti con ESR.
- [ ] Salvare l'output di `stats()` per ogni collezione significativa.
- [ ] Verificare che score di fonti diverse siano confrontati solo quando la
  scala è compatibile; non trattare `voted_up` Steam come score numerico.
- [ ] Controllare che la classificazione `steam_indie_tag` identifichi la
  coorte raccolta tramite il tag Steam, non una definizione universale di
  "indie". Un `game_type` vuoto non significa "non indie".
- [ ] Presentare backlog, score e attività speedrun come indicatori del
  campione: non sono vendite, ricavi o quote di mercato.
- [ ] Esportare in `sample/` un campione casuale di 1.000 documenti per ogni
  collezione consegnata.

## 5. Neo4j (solo se richiesto da un'altra parte del progetto)

La traccia MongoDB riportata dal gruppo non richiede Neo4j. Non va considerato
un deliverable di questa specifica consegna, a meno che una seconda traccia o
il docente lo richiedano.

- [ ] Se necessario per il progetto complessivo, definire l'identità del nodo
  `Game` e usare chiavi stabili; mantenere
  `games.join_key` e `igdb_clean.id` come identificativi distinti.
- [ ] Se richiesto, definire nodi/relazioni utili alla parte a grafo: ad esempio `Game`,
  `Genre`, `Platform`, `Developer`, `Publisher`, `Collection`/`Franchise` e
  `SIMILAR_TO`.
- [ ] Se richiesto, aggiungere i vincoli di unicità sulle chiavi dei nodi.
- [ ] Se richiesto, importare i dati e controllare quanti nodi e relazioni sono stati creati,
  inclusi ID IGDB senza corrispondenza.
- [ ] Se richiesto, collegare le speedrun ai giochi solo dopo aver verificato la mappa
  Speedrun.com → `games.join_key`.
- [ ] Se richiesto, preparare e provare query Cypher che rispondano a domande del progetto,
  per esempio giochi simili, titoli per genere/franchise o relazioni tra
  sviluppatori e giochi.
- [ ] Se richiesto, spiegare nella relazione quali domande sono più adatte al grafo e quali
  alle aggregazioni documentali MongoDB.

## 6. Completare la relazione e la consegna

- [ ] Allineare il workload nella relazione ai sei OP scelti; rimuovere o
  archiviare le bozze con workload alternativi.
- [ ] Seguire il template `RELAZIONE.md` e rispettare i limiti di parole per
  ciascuna sezione; presentare il workload prima della modellazione.
- [ ] Completare modellazione, cardinalità e motivazione di embedding,
  referencing o modello ibrido.
- [ ] Completare validazione, CRUD, indici, query/aggregation e riflessione
  critica sull'uso dell'AI, secondo il template della traccia.
- [ ] Consegnare script e documentazione nella struttura richiesta:
  `README.md`, `import/`, `schema/`, `crud/`, `indexes/`, `explain/`,
  `queries/` e `sample/`.
- [ ] Nel README spiegare come riprodurre da zero import, preprocessing,
  configurazione degli schemi e degli indici ed esecuzione delle query.
- [ ] Nella sezione CRUD, includere un update su array annidato e un upsert;
  spiegare inoltre come mantenere coerenti i dati duplicati in leaderboard.
- [ ] Riportare risultati effettivi, copertura, casi non mappati e limiti dei
  dati; non presentare soglie o prestazioni attese come risultati misurati.
- [ ] Indicare fonti, procedura di verifica delle speedrun e data/criterio di
  raccolta delle coorti.
- [ ] Nella riflessione AI (massimo 250 parole), dichiarare gli usi e
  descrivere almeno un suggerimento errato o inefficiente e come è stato
  individuato.
- [ ] Rimuovere note interne, placeholder e testo provvisorio prima della
  consegna.
