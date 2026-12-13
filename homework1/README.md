# NinjaDB – Homework 1

## Descrizione del progetto

NinjaDB è un database documentale MongoDB dedicato all'analisi del mercato dei videogiochi. Integra informazioni provenienti da diverse fonti, tra cui IGDB, Steam, HowLongToBeat, Speedrun.com e dataset pubblicati su Kaggle.

Il database consente di analizzare le recensioni, confrontare le valutazioni della critica e degli utenti, studiare la popolarità dei videogiochi e consultare le classifiche delle speedrun.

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

## Requisiti

Per eseguire il progetto sono necessari:

- Server MongoDB.
- MongoDB Shell (`mongosh`).
- Python 3 per l'esecuzione degli script di importazione e preprocessing.

## Organizzazione delle cartelle

| Cartella | Contenuto |
|---|---|
| `import/` | Script di estrazione, generazione, pulizia, preprocessing e importazione dei dati. |
| `schema/` | Schemi JSON Schema, validatori MongoDB e test di validazione. |
| `crud/` | Script per le operazioni di inserimento, lettura, aggiornamento e cancellazione. |
| `indexes/` | Script per la creazione degli indici utilizzati dalle operazioni. |
| `explain/` | Output completi di `explain("executionStats")`, prima e dopo l'applicazione degli indici. |
| `queries/` | Query e pipeline di aggregazione relative alle operazioni del workload. |
| `sample/` | Campione casuale di 1.000 documenti per ciascuna collezione. |

## Fonti dei dati

Il database integra dati provenienti dalle seguenti fonti:

- **IGDB:** metadati dei videogiochi, generi, sviluppatori e franchise.
- **Steam:** recensioni degli utenti e metriche di popolarità.
- **HowLongToBeat:** tempi di completamento e statistiche di backlog.
- **Speedrun.com:** dati relativi alle speedrun verificate.
- **Kaggle:** dataset contenenti recensioni e valutazioni provenienti da Metacritic e OpenCritic.

Gli script e le procedure utilizzati per acquisire e integrare i dati sono disponibili nella cartella `import/`.

## Esecuzione del progetto

### 1. Preparazione dell'ambiente

Avviare MongoDB Server e verificare che sia possibile collegarsi al database tramite `mongosh`.

Clonare il repository:

```bash
git clone https://github.com/ciiprosk/NinjaDB.git
cd NinjaDB/homework1
```

### 2. Importazione e preprocessing

Seguire l'ordine di esecuzione degli script documentato nella cartella `import/`, predisponendo gli eventuali dataset di origine e le credenziali richieste dalle API.

### 3. Validazione e modellazione

Eseguire gli script presenti in `schema/` per applicare i validatori e verificare il corretto funzionamento dei vincoli sulle collezioni.

### 4. Operazioni CRUD

Gli script presenti in `crud/` consentono di verificare le operazioni di inserimento, lettura, aggiornamento e cancellazione previste dal progetto.

### 5. Creazione degli indici

Eseguire gli script in `indexes/` per creare gli indici associati alle operazioni del workload.

### 6. Query e pipeline

Le interrogazioni e le pipeline di aggregazione sono disponibili nella cartella `queries/`.

### 7. Analisi delle prestazioni

La cartella `explain/` contiene i risultati delle analisi eseguite prima e dopo la creazione degli indici, permettendo di confrontare i piani di esecuzione e le relative statistiche.

### 8. Campionamento dei dati

La cartella `sample/` contiene un campione casuale di 1.000 documenti per ciascuna collezione del database.

## Documentazione

Per approfondire le scelte progettuali, il modello documentale, le operazioni del workload e i risultati sperimentali, consultare `RELAZIONE.md`.
