# NinjaDB – Homework 1

## 1. Descrizione del progetto

NinjaDB è un database documentale MongoDB dedicato all'analisi del mercato dei videogiochi. Integra informazioni provenienti da IGDB, Steam/SteamSpy, HowLongToBeat, Speedrun.com, Metacritic, OpenCritic e dataset pubblicati su Kaggle.

Il database finale `ninjaDB` è organizzato in quattro collezioni:

| Collezione | Contenuto |
|---|---|
| `games` | Metadati e metriche aggregate dei videogiochi; include un sottoinsieme di recensioni embedded. |
| `reviews` | Recensioni degli utenti e della critica, con i riferimenti al gioco recensito. |
| `speedruns` | Run verificate arricchite con l'identificativo IGDB del gioco. |
| `leaderboards` | Classifiche per gioco e categoria, con il totale delle run e le migliori dieci run embedded. |

Il database usato dagli script e dalle query è `ninjaDB`.

## 2. Struttura della consegna

```text
homework1/
├── README.md
├── RELAZIONE.md
├── import/       # acquisizione, preprocessing e costruzione delle collezioni
├── schema/       # validatori $jsonSchema e test negativi
├── crud/         # operazioni di inserimento, lettura, aggiornamento e cancellazione
├── indexes/      # creazione degli indici
├── explain/      # output di explain() prima e dopo gli indici
├── queries/      # query e pipeline del workload
├── sample/       # 1.000 documenti casuali per ciascuna collezione finale
└── stats/        # output stats() delle collezioni complete
```

La cartella `sample/` contiene:

- `games.json`
- `reviews.json`
- `speedruns.json`
- `leaderboards.json`

Ogni file contiene un campione casuale di 1.000 documenti della collezione corrispondente.

La cartella `stats/` contiene:

- `games_stats.json`
- `reviews_stats.json`
- `speedruns_stats.json`
- `leaderboards_stats.json`

Ogni file contiene l'output completo di `db.<collezione>.stats()` sulla collezione completa, dopo la creazione degli indici previsti.

## 3. Requisiti software

Per eseguire le attività MongoDB dell'Homework 1 sono necessari:

- **MongoDB Server 5.0 o successivo**. La versione 5.0 è richiesta, tra l'altro, dallo script `import/02_embed_reviews_in_gioco_merged.js`, che utilizza `$setWindowFields`.
- **MongoDB Shell (`mongosh`)**, per eseguire gli script JavaScript, le query e i comandi di amministrazione.
- **MongoDB Database Tools**, in particolare `mongoimport`, se si devono importare file JSON/JSONL come collezioni sorgente.
- **Python 3** per gli script di acquisizione e preprocessing presenti in `import/`.

Gli script Python non condividono un unico ambiente di dipendenze: in base alla procedura scelta possono richiedere librerie come `requests`, `pymongo`, `pandas`, `tqdm`, `aiohttp`, `howlongtobeatpy` e `playwright`. Nel repository non è presente un `requirements.txt` unico; verificare gli import e le istruzioni all'inizio dello script che si intende eseguire. Le procedure che usano Playwright possono richiedere anche l'installazione del browser utilizzato.

Negli esempi seguenti si assume un'istanza MongoDB locale raggiungibile con:

```text
mongodb://localhost:27017
```

Se si utilizza un altro host, una porta diversa o un'istanza autenticata, sostituire l'URI nei comandi.

## 4. Fonti dei dati e prerequisiti esterni

Il progetto integra dati provenienti da:

- **IGDB**: titoli, date di uscita, generi, piattaforme, sviluppatori, franchise e altri metadati;
- **Steam e SteamSpy**: recensioni degli utenti e metriche di popolarità;
- **HowLongToBeat**: tempi e statistiche di completamento;
- **Speedrun.com**: giochi, categorie e run verificate;
- **Metacritic e OpenCritic**: valutazioni e recensioni della critica e degli utenti;
- **Kaggle**: dataset di supporto relativi a videogiochi e recensioni.

Per dimensione e gestione, alcuni dataset grezzi, file intermedi e file di configurazione non sono inclusi nel repository Git e sono conservati nel Google Drive del gruppo. Per ricostruire il database dai dati grezzi è quindi necessario avere accesso a tali risorse e collocarle nei percorsi attesi dagli script.

Tra le risorse esterne richiamate dalle procedure sono presenti, ad esempio:

| Risorsa | Percorso/nome atteso | Utilizzo |
|---|---|---|
| `config.py` | `import/reviews/` | Configurazione locale e percorsi usati da diversi script della cartella `reviews/`. |
| Dataset giochi Metacritic | `import/reviews/kaggle/games.csv` | Input di alcune procedure di integrazione delle recensioni. |
| Dataset HowLongToBeat | `import/reviews/data/hltb/hltb_data.csv` | Dati di supporto per l'arricchimento HLTB. |
| Catalogo IGDB JSON | `import/reviews/data/raw/games_master.json` | Catalogo di supporto per il matching dei giochi. |
| Dataset grezzi/intermedi | File JSON, JSONL e CSV nelle directory di lavoro previste dagli script | Acquisizione, pulizia, normalizzazione e fusione dei dati. |

I percorsi indicati devono essere rispettati oppure aggiornati nei relativi script. Alcuni script usano percorsi relativi alla directory corrente: eseguirli dalla directory prevista oppure adattare i percorsi prima dell'esecuzione.

Le credenziali, i token e le chiavi API devono rimanere in file locali non versionati. Non caricare mai segreti su GitHub.

> **Nota sulla riproducibilità:** il repository contiene gli script e gli artefatti della consegna, ma non tutti i dataset grezzi e i file locali necessari alla ricostruzione integrale da zero. Senza le risorse esterne del gruppo non è possibile ripetere l'intera fase di acquisizione e preprocessing partendo dal solo clone Git. Le sezioni successive descrivono sia la logica della costruzione del database sia l'esecuzione delle attività sul database finale già popolato.

## 5. Organizzazione delle cartelle

| Cartella | Contenuto |
|---|---|
| `import/` | Script di acquisizione, pulizia, preprocessing, matching e integrazione delle fonti. Contiene anche procedure alternative e file di supporto conservati per documentare il lavoro. |
| `schema/` | Validatori `$jsonSchema` per le quattro collezioni finali e test di inserimento rifiutato. |
| `crud/` | Script CRUD che mostrano inserimenti, letture, aggiornamenti e cancellazioni, inclusi aggiornamenti su array annidati e upsert. |
| `indexes/` | Script per gli indici utilizzati dal workload. |
| `explain/` | Output di `explain()` e confronti prima/dopo la creazione degli indici. |
| `queries/` | Query e pipeline di aggregazione del workload. |
| `sample/` | Campioni casuali da 1.000 documenti per collezione. |
| `stats/` | Statistiche complete delle quattro collezioni finali. |

## 6. Costruzione del database dai dati sorgente

Questa sezione descrive il flusso logico degli script principali. Non tutti i file in `import/` costituiscono una pipeline unica: alcuni sono procedure alternative, esperimenti o strumenti di supporto. Prima di eseguire uno script, verificare gli input richiesti e i nomi delle collezioni utilizzate nel codice.

### 6.1 Preparazione delle collezioni sorgente

Predisporre nel database `ninjaDB` le collezioni sorgente e temporanee richieste dagli script, tra cui, a seconda della fase:

- `games` e `giochi` per l'integrazione del catalogo;
- `recensioni` per i dati delle recensioni prima della rinomina finale;
- `speedrun`, `temp_speedrun` e `temp_categories` per i dati Speedrun.com;
- i file e le collezioni di mapping necessari alla riconciliazione tra Speedrun.com e IGDB.

I documenti importati devono rispettare i campi e i tipi attesi dagli script. Per importare un file JSON/JSONL con MongoDB Database Tools, la forma generale del comando è:

```bash
mongoimport --uri "mongodb://localhost:27017/ninjaDB" \
  --collection nome_collezione \
  --file percorso/dataset.json \
  --jsonArray
```

Rimuovere `--jsonArray` quando il file è JSONL, cioè contiene un documento JSON per riga. Specificare `--drop` soltanto quando si intende sostituire integralmente la collezione esistente.

### 6.2 Integrazione del catalogo e delle recensioni

Dalla directory principale del repository, con le collezioni sorgente già predisposte:

```bash
mongosh "mongodb://localhost:27017/ninjaDB" \
  --file homework1/import/01_create_gioco_merged.js
```

Lo script usa `games` e `giochi` e costruisce la collezione intermedia `gioco_merged`.

Successivamente:

```bash
mongosh "mongodb://localhost:27017/ninjaDB" \
  --file homework1/import/02_embed_reviews_in_gioco_merged.js
```

Lo script integra nella struttura dei giochi un sottoinsieme di recensioni provenienti da `recensioni`. Richiede MongoDB 5.0 o successivo.

### 6.3 Mapping e arricchimento delle speedrun

La procedura di mapping tra i giochi di Speedrun.com e il catalogo IGDB è realizzata dallo script `import/giochi_mapping`, che legge `temp_speedrun` e `gioco_merged` e produce `speedrun_game_mapping`:

```bash
mongosh "mongodb://localhost:27017/ninjaDB" \
  --file homework1/import/giochi_mapping
```

Se sono disponibili `temp_categories` e `speedrun`, la procedura `import/aggregate_category` arricchisce le run con il nome della categoria:

```bash
mongosh "mongodb://localhost:27017/ninjaDB" \
  --file homework1/import/aggregate_category
```

Dopo aver predisposto `speedrun` e `speedrun_game_mapping`, creare `speedrun_enriched`:

```bash
mongosh "mongodb://localhost:27017/ninjaDB" \
  --file homework1/import/04_create_speedrun_enriched.js
```

**Vincolo dello script:** `04_create_speedrun_enriched.js` controlla esplicitamente i conteggi della versione del dataset utilizzata dal gruppo: 5.001.253 run sorgente, 49.665 documenti di mapping e 28.585 mapping con stato `mapped`. Se questi conteggi differiscono, lo script si interrompe intenzionalmente; non modificare i controlli senza prima verificare la provenienza e la coerenza dei dati.

### 6.4 Creazione delle leaderboard e collezioni finali

Dopo aver creato `speedrun_enriched`, eseguire:

```bash
mongosh "mongodb://localhost:27017/ninjaDB" \
  --file homework1/import/leaderboard_script
```

Lo script genera `leaderboards`, archivia in `ninjaDB_etl` alcune collezioni sorgente/intermedie e rinomina le collezioni finali:

- `gioco_merged` → `games`;
- `recensioni` → `reviews`;
- `speedrun_enriched` → `speedruns`.

> **Operazione non reversibile senza backup:** `leaderboard_script` esegue operazioni di rinomina tra database e modifica la struttura di `ninjaDB`. Prima di eseguirlo, effettuare un backup e controllare che tutte le collezioni intermedie richieste siano presenti.

La cartella `import/` contiene anche procedure di pulizia e verifica, tra cui `eliminazione_mil_speedrun`. Questa procedura elimina da `speedruns` i documenti senza `igdb_id` intero e aggiorna il validatore della collezione: eseguirla soltanto dopo aver creato le collezioni finali e applicato il validatore, dopo aver verificato che si intenda davvero eliminare i documenti non mappati.

## 7. Esecuzione delle attività dell'Homework 1 sul database finale

I passaggi seguenti presuppongono che `ninjaDB` contenga già le quattro collezioni finali (`games`, `reviews`, `speedruns`, `leaderboards`). Eseguire i comandi dalla directory principale del repository.

### 7.1 Verifica iniziale

Aprire la shell:

```bash
mongosh "mongodb://localhost:27017/ninjaDB"
```

Verificare le collezioni e i conteggi:

```javascript
show collections

db.games.countDocuments()
db.reviews.countDocuments()
db.speedruns.countDocuments()
db.leaderboards.countDocuments()
```

I conteggi dello snapshot incluso nella consegna sono:

| Collezione | Documenti | Indici totali (incluso `_id_`) |
|---|---:|---:|
| `games` | 386.544 | 4 |
| `reviews` | 5.284.030 | 2 |
| `speedruns` | 3.711.182 | 2 |
| `leaderboards` | 107.928 | 2 |

I valori corrispondono agli output conservati in `stats/` e rappresentano lo snapshot del database usato per la consegna; possono variare se i dati vengono modificati o ricostruiti.

### 7.2 Applicazione dei validatori e test negativi

Applicare i validatori alle quattro collezioni:

```bash
mongosh "mongodb://localhost:27017/ninjaDB" \
  --file homework1/schema/schema.js
```

Poi eseguire i test negativi:

```bash
mongosh "mongodb://localhost:27017/ninjaDB" \
  --file homework1/schema/test_rejected_inserts.js
```

Il secondo script tenta un inserimento non valido per ciascuna collezione e verifica che MongoDB lo rifiuti con errore di validazione. Deve essere eseguito dopo `schema.js`.

### 7.3 Creazione degli indici

Eseguire gli script di `indexes/` sul database `ninjaDB`:

```bash
mongosh "mongodb://localhost:27017/ninjaDB" \
  --file homework1/indexes/idx_games_igdb_franchises.js

mongosh "mongodb://localhost:27017/ninjaDB" \
  --file homework1/indexes/indx_pipe4_games.js

mongosh "mongodb://localhost:27017/ninjaDB" \
  --file homework1/indexes/idx_reviews_esr.js

mongosh "mongodb://localhost:27017/ninjaDB" \
  --file homework1/indexes/idx_speedrun_emulations.js

mongosh "mongodb://localhost:27017/ninjaDB" \
  --file homework1/indexes/idx_leaderboard_igdb_id_category_name.js
```

La configurazione finale attesa, compreso l'indice automatico `_id_`, è:

| Collezione | Numero totale di indici |
|---|---:|
| `games` | 4 |
| `reviews` | 2 |
| `speedruns` | 2 |
| `leaderboards` | 2 |

Per verificarla da `mongosh`:

```javascript
for (const name of ["games", "reviews", "speedruns", "leaderboards"]) {
  print(`--- ${name} ---`);
  printjson(db.getCollection(name).getIndexes());
}
```

### 7.4 Esecuzione delle query

Le query e le pipeline sono nella cartella `queries/`:

| File | Operazione |
|---|---|
| `op1_query.js` | Ricerca della leaderboard di un gioco e categoria. |
| `op2_query.js` | Ricerca e ordinamento di recensioni secondo il workload OP2; include `explain()`. |
| `op3_aggregate.js` | Aggregazione delle speedrun per gioco e categoria, con `$lookup` su `games`. |
| `op4_aggregate.js` | Aggregazione su giochi e recensioni, con `$lookup`; include `explain()`. |
| `op5_aggregate.js` | Ricerca e ordinamento dei giochi appartenenti al franchise Final Fantasy. |
| `op7_query.js` | Confronto delle migliori run su hardware originale ed emulatore. |

Esempio di esecuzione:

```bash
mongosh "mongodb://localhost:27017/ninjaDB" \
  --file homework1/queries/op1_query.js
```

Per eseguire un'altra query, sostituire il percorso del file. Alcuni script (`op2_query.js` e `op4_aggregate.js`) salvano l'output di `explain()` in un percorso assoluto specifico del computer usato durante lo sviluppo: prima di rieseguirli su un altro sistema, modificare la variabile/percorso di output nel file e puntarla a una posizione locale valida. Gli output già raccolti per la consegna sono conservati in `explain/`.

### 7.5 Esecuzione delle operazioni CRUD

Gli script CRUD usano dati di prova riferiti al gioco `Serious Sam 3: BFE` (`_id`/`igdb_id` 527) e alla relativa leaderboard. Per eseguire il ciclo completo, mantenere questo ordine:

```bash
mongosh "mongodb://localhost:27017/ninjaDB" --file homework1/crud/1_createSpeedrunReview.js
mongosh "mongodb://localhost:27017/ninjaDB" --file homework1/crud/2_readLeaderboardGame.js
mongosh "mongodb://localhost:27017/ninjaDB" --file homework1/crud/3_updateLeaderboard.js
mongosh "mongodb://localhost:27017/ninjaDB" --file homework1/crud/4_delete.js
```

Gli script di creazione e aggiornamento inseriscono dati di prova e modificano i dati denormalizzati; lo script di cancellazione rimuove i record di test e riallinea la leaderboard e i contatori interessati. Eseguire il ciclo su una copia del database o dopo aver effettuato un backup. Lo script `4_delete.js` è la fase di pulizia del ciclo.

### 7.6 Output di explain()

La cartella `explain/` contiene i risultati sperimentali raccolti per le operazioni del workload, prima e dopo l'applicazione degli indici:

- OP1: `op1_index.md`;
- OP2: `op2_before_index.json`, `op2_after_index.json`;
- OP3: `op3_preindex.json`, `op3_postindex.json`;
- OP4: `op4_ZERO.json`, `op4_idx_composto.json`, `op4_lookup_idx.json`, `op4_all_idx.json`;
- OP5: `op5_before_index.md`, `op5_after_index.md`, `op5_discarded_indexes.md`;
- OP7: `op7_preindex.json`, `op7_postindex.json`, `op7_emulated_preindex.json`, `op7_emulated_postindex.json`.

Questi file documentano le misurazioni raccolte durante il progetto. Per ripetere gli esperimenti, eseguire la query corrispondente sullo stesso dataset e confrontare il piano prima e dopo la creazione dell'indice; non confrontare misure ottenute su dataset o configurazioni differenti.

**Controllo di coerenza OP5:** nella versione del repository esaminata, `op5_before_index.md` e `op5_after_index.md` riportano una precedente pipeline che raggruppa i giochi per franchise, mentre `queries/op5_aggregate.js` contiene una query che filtra direttamente il franchise `Final Fantasy`. Prima della consegna, rigenerare gli explain sulla query attuale oppure riallineare la query agli output conservati: lo script, gli explain e i valori riportati nella relazione devono riferirsi alla stessa operazione.

### 7.7 Generazione dei sample

La traccia richiede un campione casuale di 1.000 documenti per ogni collezione. Dalla directory principale del repository creare, se necessario, la cartella:

```bash
mkdir -p homework1/sample
```

Per generare e salvare il campione di `games`:

```bash
mongosh "mongodb://localhost:27017/ninjaDB" --quiet --eval \
'print(EJSON.stringify(db.games.aggregate([{ $sample: { size: 1000 } }]).toArray(), null, 2))' \
> homework1/sample/games.json
```

Ripetere per le altre collezioni sostituendo il nome della collezione e del file:

```bash
mongosh "mongodb://localhost:27017/ninjaDB" --quiet --eval \
'print(EJSON.stringify(db.reviews.aggregate([{ $sample: { size: 1000 } }]).toArray(), null, 2))' \
> homework1/sample/reviews.json

mongosh "mongodb://localhost:27017/ninjaDB" --quiet --eval \
'print(EJSON.stringify(db.speedruns.aggregate([{ $sample: { size: 1000 } }]).toArray(), null, 2))' \
> homework1/sample/speedruns.json

mongosh "mongodb://localhost:27017/ninjaDB" --quiet --eval \
'print(EJSON.stringify(db.leaderboards.aggregate([{ $sample: { size: 1000 } }]).toArray(), null, 2))' \
> homework1/sample/leaderboards.json
```

Ogni output è un array JSON di 1.000 documenti. Se una collezione contiene meno di 1.000 documenti, `$sample` restituisce tutti i documenti disponibili.

### 7.8 Generazione degli stats

La traccia richiede anche gli output di `stats()` delle collezioni complete, non dei campioni. Eseguire questa fase dopo aver creato gli indici, così gli output riportano anche il numero e la dimensione degli indici:

```bash
mkdir -p homework1/stats

mongosh "mongodb://localhost:27017/ninjaDB" --quiet --eval \
'print(EJSON.stringify(db.games.stats(), null, 2))' \
> homework1/stats/games_stats.json

mongosh "mongodb://localhost:27017/ninjaDB" --quiet --eval \
'print(EJSON.stringify(db.reviews.stats(), null, 2))' \
> homework1/stats/reviews_stats.json

mongosh "mongodb://localhost:27017/ninjaDB" --quiet --eval \
'print(EJSON.stringify(db.speedruns.stats(), null, 2))' \
> homework1/stats/speedruns_stats.json

mongosh "mongodb://localhost:27017/ninjaDB" --quiet --eval \
'print(EJSON.stringify(db.leaderboards.stats(), null, 2))' \
> homework1/stats/leaderboards_stats.json
```

`stats()` descrive la collezione completa: numero di documenti, dimensioni, numero di indici e dimensioni degli indici, oltre ad altre statistiche del motore di storage.

## 8. Nota su Git e file JSON

Nel `.gitignore` del repository è presente una regola generale `*.json`, usata per evitare di versionare file JSON voluminosi o intermedi. I sample e gli stats richiesti dalla consegna devono però essere inclusi. Dopo la regola `*.json`, assicurarsi che siano presenti queste eccezioni:

```gitignore
!homework1/sample/
!homework1/sample/*.json
!homework1/stats/
!homework1/stats/*.json
```

Verificare che Git li rilevi prima del commit:

```bash
git status --short
```

## 9. Documentazione di riferimento

Per le motivazioni delle scelte di workload e modellazione, i validatori, le operazioni CRUD, la giustificazione degli indici e l'analisi delle query, consultare `RELAZIONE.md`.
