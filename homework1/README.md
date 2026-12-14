# NinjaDB – Homework 1

## Descrizione del progetto

NinjaDB è un database documentale MongoDB dedicato all'analisi del mercato dei videogiochi. Integra informazioni provenienti da diverse fonti, tra cui IGDB, Steam, HowLongToBeat, Speedrun.com e dataset pubblicati su Kaggle.

Il database consente di analizzare le recensioni, confrontare le valutazioni della critica e degli utenti, studiare la popolarità dei videogiochi e consultare le classifiche delle speedrun.

Il database finale è organizzato in quattro collezioni principali:

| Collezione | Contenuto |
|---|---|
| `games` | Informazioni e metriche aggregate relative ai videogiochi. |
| `reviews` | Recensioni degli utenti e della critica. |
| `speedruns` | Speedrun arricchite con il riferimento al corrispondente gioco IGDB. |
| `leaderboards` | Classifiche delle migliori run per gioco e categoria. |

Il database utilizzato dagli script è denominato `ninjaDB`.

## Struttura dell'Homework 1

```text
homework1/
├── RELAZIONE.md
├── README.md
├── import/
├── schema/
├── crud/
├── indexes/
├── explain/
├── queries/
└── sample/
```

## Requisiti software

Per utilizzare il progetto sono necessari:

- **MongoDB Server 5.0 o successivo** e **MongoDB Shell (`mongosh`)**. La versione minima è richiesta, tra l'altro, da uno degli script di integrazione delle recensioni che utilizza `$setWindowFields`.
- **MongoDB Database Tools**, in particolare `mongoimport`, per importare file JSON e JSONL quando richiesto.
- **Python 3** per gli script di acquisizione, pulizia e preprocessing.
- Le librerie Python richieste dai singoli script. In base alle procedure utilizzate possono essere necessarie `requests`, `aiohttp`, `pandas`, `pymongo`, `howlongtobeatpy` e `playwright`.
- **Chromium per Playwright**, soltanto per gli script di scraping che utilizzano Playwright.

Le dipendenze Python possono essere installate in un ambiente virtuale. Ad esempio:

```bash
python -m venv .venv
source .venv/bin/activate
pip install requests aiohttp pandas pymongo howlongtobeatpy playwright
```

Per gli script che utilizzano Playwright è inoltre necessario installare il browser:

```bash
playwright install chromium
```

Non tutti gli script richiedono tutte le librerie elencate: installare le dipendenze in funzione delle procedure che si intende eseguire.

## Organizzazione delle cartelle

| Cartella | Contenuto |
|---|---|
| `import/` | Script e dati di supporto per acquisizione, pulizia, preprocessing, integrazione e importazione dei dati. Contiene anche procedure alternative e script conservati per tracciabilità. |
| `schema/` | Schemi JSON Schema, validatori MongoDB e test di validazione. |
| `crud/` | Script per le operazioni di inserimento, lettura, aggiornamento e cancellazione. |
| `indexes/` | Script per la creazione degli indici utilizzati dalle operazioni del workload. |
| `explain/` | Output di `explain("executionStats")`, prima e dopo l'applicazione degli indici. |
| `queries/` | Query e pipeline di aggregazione relative alle operazioni del workload. |
| `sample/` | Campioni di documenti delle collezioni del database. |

## Fonti dei dati e prerequisiti esterni

Il database integra dati provenienti dalle seguenti fonti:

- **IGDB:** metadati dei videogiochi, generi, sviluppatori, franchise e altre informazioni descrittive.
- **Steam e SteamSpy:** recensioni degli utenti, identificativi delle applicazioni e metriche di popolarità.
- **HowLongToBeat:** tempi di completamento e statistiche relative ai giochi.
- **Speedrun.com:** giochi, categorie e run verificate.
- **Kaggle:** dataset relativi a videogiochi, recensioni e valutazioni, inclusi dati Metacritic e OpenCritic.

Per ragioni di dimensione e gestione dei dati, alcuni dataset grezzi, file intermedi e file di configurazione sono conservati nel Google Drive del gruppo e non vengono inclusi nel repository Git. Prima di eseguire gli script che ne dipendono, è quindi necessario recuperare tali risorse e collocarle nei percorsi attesi dagli script.

Tra le risorse esterne richieste da alcune procedure sono presenti, a titolo esemplificativo:

| Risorsa | Percorso/nome atteso nello script | Utilizzo |
|---|---|---|
| File di configurazione Python `config.py` | Cartella `import/reviews/` | Definisce percorsi locali e parametri utilizzati da diversi script della cartella `reviews/`. |
| Dataset giochi Metacritic | `import/reviews/kaggle/games.csv` | Utilizzato dallo script `reviews/002.meta_steam.py`. |
| Dataset HowLongToBeat | `import/reviews/data/hltb/hltb_data.csv` | Utilizzato per confrontare i giochi già presenti su HowLongToBeat. |
| Catalogo IGDB in formato JSON | `import/reviews/data/raw/games_master.json` | Utilizzato dallo script `reviews/3.hltb.py`. |
| Dataset grezzi e intermedi di recensioni e metriche | File JSON, JSONL o CSV nella directory di lavoro degli script di `reviews/` | Utilizzati dalle procedure di pulizia e fusione dei dati. I nomi sono riconosciuti dagli script in base a prefissi o parole chiave. |
| File grezzi delle speedrun e cataloghi di supporto | Percorsi configurati dagli script della cartella `import/` | Utilizzati dalle procedure di acquisizione, pulizia e mapping dei dati Speedrun.com. |

I nomi e i percorsi indicati devono essere rispettati oppure aggiornati nelle costanti dei relativi script. In particolare, diversi script utilizzano percorsi relativi alla directory dalla quale vengono eseguiti: è quindi importante mantenere la struttura di cartelle prevista o avviare gli script dalla directory corretta.

Gli script che importano `config.py` non possono essere eseguiti senza tale file. La configurazione può essere recuperata dal Google Drive del gruppo; eventuali token, chiavi API, password o credenziali personali devono rimanere locali e non devono essere caricati su GitHub.

## Cartella `import/`

La cartella `import/` conserva gli script utilizzati o sviluppati durante le diverse fasi di acquisizione e costruzione del database. Non tutti i file costituiscono un'unica pipeline lineare: alcuni sono procedure di supporto, altri rappresentano alternative o esperimenti mantenuti per documentare il lavoro svolto.

### Costruzione e integrazione delle collezioni

I principali script MongoDB relativi alla costruzione delle collezioni sono:

| Script | Funzione |
|---|---|
| `01_create_gioco_merged.js` | Integra le informazioni presenti nelle collezioni `games` e `giochi`, generando la collezione intermedia `gioco_merged`. |
| `02_embed_reviews_in_gioco_merged.js` | Integra nella struttura dei giochi le recensioni provenienti dalla collezione `recensioni`. |
| `giochi_mapping` | Associa i giochi provenienti da Speedrun.com ai giochi del catalogo integrato IGDB, producendo `speedrun_game_mapping`. |
| `aggregate_category` | Arricchisce le run con il nome della categoria recuperato dalla collezione `temp_categories`. |
| `04_create_speedrun_enriched.js` | Arricchisce le run con l'identificativo IGDB del gioco e genera `speedrun_enriched`. |
| `leaderboard_script` | Genera `leaderboards`, archivia le collezioni intermedie previste dallo script e rinomina le collezioni finali secondo la struttura del database. |

### Acquisizione e preparazione delle speedrun

La cartella contiene inoltre script di supporto per l'acquisizione e la preparazione dei dati Speedrun.com:

- `category_id.py`: recupera le categorie associate ai giochi e produce un file JSONL.
- `esporta_catalogo_speedrun.py`: esporta il catalogo dei giochi da Speedrun.com.
- `fetch_speedrun.py` e `clean_speedruns.py`: procedure di acquisizione e pulizia dei dati grezzi delle run.
- `giochi_risolti.jsonl`: file di dati relativo alla risoluzione/mappatura dei giochi.
- `giochi_mapping`: procedura MongoDB per associare il catalogo Speedrun.com al catalogo IGDB.

L'esecuzione di queste procedure richiede i relativi file sorgente e le collezioni temporanee previste dagli script. I file prodotti da uno script non devono essere considerati automaticamente equivalenti agli input di un altro: prima dell'importazione occorre verificare formato, campi e struttura attesi.

Alcuni script sono stati conservati per documentare tentativi o procedure precedenti e non fanno parte necessariamente della ricostruzione completa del database finale. In particolare, `fetch_speedrun.py` è configurato per scaricare 280 pagine da 200 run ciascuna; non rappresenta quindi, da solo, la procedura di acquisizione dell'intero archivio di run utilizzato nel risultato finale. Inoltre, `clean_speedruns.py` stampa un comando di importazione nel database storico `videogiochi`: prima di riutilizzarlo occorre verificare e, se necessario, aggiornare il database di destinazione. Anche alcuni script nella sottocartella `reviews/` fanno riferimento a collezioni o database utilizzati durante fasi precedenti.

### Recensioni e procedure alternative

La sottocartella `import/reviews/` raccoglie gli script sviluppati per acquisire, pulire, arricchire e integrare dati provenienti da Steam, SteamSpy, Metacritic, OpenCritic, HowLongToBeat e Kaggle.

In particolare, contiene:

- script per il recupero dei dati Steam e SteamSpy;
- script per il filtraggio e il campionamento del catalogo;
- procedure per il recupero dei dati HowLongToBeat;
- script per la pulizia e normalizzazione dei dataset;
- procedure di fusione dei dati e generazione dei file finali;
- script specifici per acquisizioni e verifiche su giochi recenti.

Tra gli script di questa sottocartella è presente `merged_file.py`, che combina i dataset precedentemente preparati e genera i file finali previsti dalla procedura. Gli altri script svolgono attività di acquisizione, pulizia, arricchimento o verifica dei dati. Non costituiscono necessariamente una sequenza unica: prima dell'esecuzione occorre verificare gli input richiesti, i percorsi utilizzati e le collezioni di destinazione.

### Altri script di supporto

Nella cartella sono presenti anche procedure per l'arricchimento delle recensioni, la pulizia e la verifica dei dati, oltre a script di supporto conservati per completezza. Alcuni possono fare riferimento a collezioni o database temporanei utilizzati durante le fasi di sviluppo: prima dell'esecuzione è necessario controllare i nomi del database, delle collezioni e i percorsi dei file indicati nello script.

## Preparazione ed esecuzione

### 1. Preparazione dell'ambiente

Avviare MongoDB Server e verificare la connessione tramite `mongosh`. Clonare il repository e accedere alla cartella dell'Homework 1:

```bash
git clone https://github.com/ciiprosk/NinjaDB.git
cd NinjaDB/homework1
```

Recuperare dal Google Drive del gruppo i dataset e gli eventuali file di configurazione richiesti dalle procedure che si intende eseguire.

### 2. Preparazione delle collezioni e dei dati sorgente

Prima di eseguire gli script di integrazione, predisporre nel database `ninjaDB` le collezioni sorgente e temporanee richieste. A seconda della procedura, gli script fanno riferimento a collezioni quali `games`, `giochi`, `recensioni`, `speedrun`, `temp_speedrun` e `temp_categories`.

I file JSON e JSONL possono essere importati con `mongoimport`, specificando il database e la collezione attesi dallo script. I nomi e i campi dei documenti devono essere coerenti con quelli utilizzati nelle query MongoDB.

### 3. Integrazione dei dati

Quando sono disponibili le collezioni sorgente richieste, gli script principali di `import/` permettono di costruire le collezioni intermedie e finali. A livello logico, il processo comprende:

1. integrazione del catalogo dei giochi e dei metadati IGDB;
2. integrazione delle recensioni nella struttura dei giochi;
3. mapping tra i giochi di Speedrun.com e il catalogo IGDB;
4. arricchimento delle run con le informazioni sulle categorie e con l'identificativo IGDB;
5. generazione delle classifiche (`leaderboards`) e organizzazione delle collezioni finali.

L'ordine preciso dipende dalle collezioni sorgente già predisposte e dai file disponibili. Fare riferimento ai controlli iniziali e ai commenti presenti in ciascuno script prima di eseguirlo.

Gli script `leaderboard_script` ed `eliminazione_mil_speedrun` modificano la struttura o il contenuto delle collezioni: il primo archivia e rinomina collezioni, mentre il secondo elimina documenti che non soddisfano il criterio previsto. Eseguirli solo dopo aver verificato gli input e aver predisposto un backup del database.

Per l'esecuzione di uno script JavaScript tramite MongoDB Shell è possibile utilizzare:

```bash
mongosh "mongodb://localhost:27017" --file import/nome_script.js
```

Per i file JavaScript senza estensione, indicare il nome esatto del file dopo `--file`.

### 4. Validazione e modellazione

Eseguire gli script presenti in `schema/` per applicare i validatori e verificare il corretto funzionamento dei vincoli sulle collezioni.

### 5. Operazioni CRUD

Gli script presenti in `crud/` consentono di verificare le operazioni di inserimento, lettura, aggiornamento e cancellazione previste dal progetto.

### 6. Creazione degli indici

Eseguire gli script in `indexes/` per creare gli indici associati alle operazioni del workload.

### 7. Query e pipeline

Le interrogazioni e le pipeline di aggregazione sono disponibili nella cartella `queries/`.

### 8. Analisi delle prestazioni

La cartella `explain/` contiene i risultati delle analisi eseguite prima e dopo la creazione degli indici, permettendo di confrontare i piani di esecuzione e le relative statistiche.

### 9. Campionamento dei dati

La cartella `sample/` contiene campioni di documenti delle collezioni del database, utilizzati per fornire esempi della struttura dei dati.

## Documentazione

Per approfondire le scelte progettuali, il modello documentale, le operazioni del workload e i risultati sperimentali, consultare `RELAZIONE.md`.
