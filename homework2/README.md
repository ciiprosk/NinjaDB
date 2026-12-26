# NinjaDB – Neo4j: Setup ed esecuzione

## 1. Descrizione del progetto

NinjaDB utilizza Neo4j per rappresentare i dati relativi al mercato dei videogiochi attraverso un database a grafo.

A differenza della struttura documentale utilizzata in MongoDB, Neo4j permette di rappresentare direttamente le entità del progetto come nodi e le loro connessioni come relazioni.

Il grafo comprende diverse tipologie di entità:

- `Game`: videogiochi;
- `Genre`: generi;
- `Franchise`: franchise;
- `Collection`: collezioni;
- `Developer`: sviluppatori;
- `Platform`: piattaforme;
- `Theme`: temi;
- `Speedrun`: run verificate;
- `Speedrunner`: giocatori;
- `Category`: categorie delle speedrun.

Il database utilizzato dagli script è `ninjaDB`.

Questa documentazione descrive la configurazione dell'ambiente, l'importazione dei dati e la creazione delle relazioni necessarie per costruire il grafo finale.

## 2. Struttura della consegna

La struttura delle cartelle prevista è la seguente:

```
homework2/
│
├── .env
│
└── neo4j/
    │
    └── import/
        │
        ├── create_relationships/
        │   ├── games_collections.py
        │   ├── games_developer.py
        │   ├── games_franchises.py
        │   ├── games_genres.py
        │   └── platforms_games.py
        │
        ├── export_mongo/
        │   ├── export_collection_franchise.js
        │   ├── export_collection_franchise_GAMES.js
        │   ├── export_developers_id.py
        │   ├── export_games.js
        │   ├── export_genres.js
        │   ├── export_speedrun.js
        │   ├── export_speedruns.js
        │   └── export_themes_to_neo4j_csv.py
        │
        ├── import_collections.py
        ├── import_developers.py
        ├── import_franchises.py
        ├── import_games.py
        ├── import_genres.py
        ├── import_platforms.py
        ├── import_speedrun_platform_relationships.py
        ├── import_speedruns_categories_speedrunners.py
        └── import_themes.py
```

Il file `.env` deve rimanere nella root del progetto:

```
homework2/.env
```

## 3. Requisiti software

Per configurare ed eseguire la parte Neo4j del progetto sono necessari:

- **Python 3**, per eseguire gli script di importazione e creazione delle relazioni.
- **Neo4j Desktop oppure Neo4j Server**, con un'istanza del database avviata.
- **Neo4j Browser**, per verificare il grafo ed eseguire le query Cypher.
- **MongoDB**, necessario durante le operazioni che recuperano direttamente i dati dalla collection `games`.
- **MongoDB Shell (**`**mongosh**`**)**, per eseguire gli script JavaScript di esportazione presenti in `export_mongo/`.
- **Python packages**, richiesti dagli script per interagire con Neo4j, MongoDB e il file `.env`.

Tra le librerie Python utilizzate dalle procedure possono essere necessarie:

```
pip install neo4j python-dotenv pymongo
```

Si consiglia di verificare gli import presenti nei singoli script prima dell'esecuzione, per installare eventuali ulteriori dipendenze.

È inoltre necessario avere accesso al database MongoDB utilizzato dal progetto e disporre delle credenziali corrette per entrambi i database.

## 4. Configurazione dell'ambiente

### 4.1 Configurazione del file `.env`

Creare il file `.env` nella root `homework2/`.

Esempio di configurazione:

```
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_USER=neo4j
NEO4J_PASSWORD=INSERIRE_PASSWORD_NEO4J
NEO4J_DATABASE=ninjaDB

MONGO_URI=INSERIRE_MONGO_URI
MONGO_DB=ninjaDB
MONGO_COLLECTION=games

# TWITCH / IGDB
TWITCH_CLIENT_ID=IL_TUO_CLIENT_ID
TWITCH_CLIENT_SECRET=IL_TUO_CLIENT_SECRET
```

Sostituire i valori di esempio con le credenziali e gli indirizzi effettivamente utilizzati.

Il file `.env` contiene le informazioni necessarie per stabilire le connessioni ai database. Deve quindi essere presente nella root del progetto e non deve essere condiviso pubblicamente.

### 4.2 Avvio dei database

Prima di avviare gli script:

1. Avviare l'istanza Neo4j.
2. Verificare che il database `ninjaDB` sia disponibile.
3. Verificare che MongoDB sia raggiungibile, soprattutto per l'importazione dei Theme.
4. Controllare che il file `.env` contenga le credenziali corrette.

## 5. Organizzazione degli script e dei dataset

La cartella `neo4j/import/` contiene gli script necessari per popolare il database a grafo.

Le sottocartelle hanno funzioni distinte:

|Cartella|Contenuto|
|---|---|
|`import/`|Script Python per l'importazione dei nodi e la gestione delle entità principali.|
|`import/create_relationships/`|Script Python dedicati alla creazione delle relazioni tra Game e le altre entità.|
|`import/export_mongo/`|Script JavaScript e Python utilizzati per esportare i dati da MongoDB e preparare i file necessari all'importazione in Neo4j.|

### 5.1 Dataset necessari

I file CSV necessari sono disponibili nella cartella Google Drive condivisa del progetto.

Prima di eseguire gli script:

1. Aprire la cartella Google Drive condivisa.
2. Scaricare i file CSV richiesti.
3. Copiarli nella cartella `homework2/neo4j/import/`.
4. Verificare che i nomi dei file corrispondano esattamente a quelli attesi dagli script.

|File|Utilizzo|
|---|---|
|`games.csv`|Importazione dei nodi Game|
|`genres.csv`|Importazione dei nodi Genre|
|`franchises.csv`|Importazione dei nodi Franchise|
|`collections.csv`|Importazione dei nodi Collection|
|`neo4j_developers_v5.csv`|Importazione dei nodi Developer|
|`platform_mapping_final.csv`|Importazione dei nodi Platform|
|`speedruns.csv`|Importazione degli Speedrun|
|`speedrunners.csv`|Importazione degli Speedrunner|
|`categories.csv`|Importazione delle Category|
|`genres_games.csv`|Relazioni Game–Genre|
|`franchises_games.csv`|Relazioni Game–Franchise|
|`collections_games.csv`|Relazioni Game–Collection|
|`neo4j_game_developers_v5.csv`|Relazioni Game–Developer|
|`games_platforms_resolved.csv`|Relazioni Game–Platform|
|`speedrun_platforms_resolved.csv`|Relazioni Speedrun–Platform|

L'importazione dei Theme non richiede un ulteriore CSV: i dati vengono letti direttamente dalla collection MongoDB `games`.

## 6. Costruzione del database

Questa sezione descrive la procedura necessaria per importare i dati e costruire il grafo Neo4j.

L'importazione deve seguire un ordine preciso, in modo da garantire che tutti i nodi necessari siano già presenti quando vengono create le relazioni.

### 6.1 Directory di esecuzione

Tutti i comandi riportati di seguito devono essere eseguiti dalla cartella `homework2/neo4j/import/`.

```
cd homework2/neo4j/import
```

### 6.2 Fase 1 – Importazione dei nodi delle entità principali

Per prima cosa vengono importati i nodi delle entità indipendenti associate ai giochi:

```
python import_genres.py
python import_franchises.py
python import_collections.py
python import_developers.py
python import_platforms.py
```

Questa fase crea i seguenti tipi di nodi:

- `Genre`
- `Franchise`
- `Collection`
- `Developer`
- `Platform`

Gli script creano anche i rispettivi vincoli di unicità.

### 6.3 Fase 2 – Importazione dei Game

Dopo aver importato le entità principali, eseguire:

```
python import_games.py
```

Questo script importa i nodi `Game`, che costituiscono l'entità centrale del grafo e saranno utilizzati per creare le relazioni con le altre entità.

### 6.4 Fase 3 – Importazione degli Speedrun

Gli Speedrun vengono gestiti separatamente, perché lo script dedicato importa contemporaneamente i nodi e crea le relative relazioni.

Eseguire:

```
python import_speedruns_categories_speedrunners.py
```

Lo script importa i nodi:

- `Speedrun`
- `Speedrunner`
- `Category`

e crea automaticamente le seguenti relazioni:

```
(Game)-[:HAS_SPEEDRUN]->(Speedrun)
(Speedrun)-[:PERFORMED_BY]->(Speedrunner)
(Speedrun)-[:IN_CATEGORY]->(Category)
```

È quindi necessario che i nodi `Game` siano già presenti nel database.

### 6.5 Fase 4 – Importazione dei Theme

I Theme vengono gestiti tramite uno script dedicato, che recupera i dati direttamente dalla collection `games` di MongoDB.

Eseguire:

```
python import_themes.py
```

Lo script crea i nodi `Theme` e le relative relazioni:

```
(Game)-[:HAS_THEME]->(Theme)
```

È necessario che MongoDB sia raggiungibile e che i parametri di connessione nel file `.env` siano corretti.

### 6.6 Fase 5 – Creazione delle relazioni tra Game ed entità principali

Una volta importati tutti i nodi necessari, eseguire gli script presenti nella cartella `create_relationships/`:

```
python create_relationships/games_genres.py
python create_relationships/games_franchises.py
python create_relationships/games_collections.py
python create_relationships/games_developer.py
python create_relationships/platforms_games.py
```

Questi script creano rispettivamente le seguenti relazioni:

```
(Game)-[:HAS_GENRE]->(Genre)
(Game)-[:BELONGS_TO_FRANCHISE]->(Franchise)
(Game)-[:BELONGS_TO_COLLECTION]->(Collection)
(Game)-[:DEVELOPED_BY]->(Developer)
(Game)-[:AVAILABLE_ON]->(Platform)
```

### 6.7 Fase 6 – Importazione delle relazioni tra Speedrun e Platform

Infine, eseguire:

```
python import_speedrun_platform_relationships.py
```

Questo script crea le relazioni:

```
(Speedrun)-[:ON_PLATFORM]->(Platform)
```

I nodi `Speedrun` e `Platform` devono essere già presenti nel database.

**Nota:** a differenza dell'importazione delle entità principali, che prevede una fase di creazione dei nodi e una successiva fase di creazione delle relazioni, gli script dedicati agli Speedrun gestiscono entrambe le operazioni in un'unica procedura. Anche i Theme vengono importati insieme alle relative relazioni tramite il loro script dedicato.

## 7. Verifica del database finale

Al termine dell'esecuzione, è possibile verificare la presenza dei nodi e delle relazioni direttamente da Neo4j Browser.

### 7.1 Conteggio dei nodi

La seguente query restituisce il numero di nodi presenti per ciascuna etichetta:

```
MATCH (n)
RETURN labels(n) AS NodeType, count(n) AS Total
ORDER BY NodeType;
```

### 7.2 Conteggio delle relazioni

La query seguente restituisce il numero di relazioni presenti per ciascuna tipologia:

```
MATCH ()-[r]->()
RETURN type(r) AS RelationshipType, count(r) AS Total
ORDER BY RelationshipType;
```

### 7.3 Visualizzazione di un esempio di grafo

Per visualizzare un campione delle relazioni tra i giochi e le altre entità:

```
MATCH (g:Game)-[r]->(n)
RETURN g, r, n
LIMIT 50;
```

### 7.4 Verifica delle relazioni degli Speedrun

Per controllare le connessioni tra Game, Speedrun, Speedrunner, Category e Platform:

```
MATCH (g:Game)-[:HAS_SPEEDRUN]->(s:Speedrun)
OPTIONAL MATCH (s)-[:PERFORMED_BY]->(sr:Speedrunner)
OPTIONAL MATCH (s)-[:IN_CATEGORY]->(c:Category)
OPTIONAL MATCH (s)-[:ON_PLATFORM]->(p:Platform)
RETURN g, s, sr, c, p
LIMIT 50;
```

Le query permettono di verificare che i nodi siano stati importati correttamente e che le relazioni previste siano presenti.

## 8. Note importanti

- Gli script devono essere eseguiti nell'ordine indicato.
- I CSV devono essere presenti nella cartella `neo4j/import/` prima di avviare gli script che li utilizzano.
- Il file `.env` deve essere presente nella root del progetto `homework2/`.
- Le credenziali non devono essere condivise o caricate su repository pubblici.
- MongoDB deve essere disponibile durante l'importazione dei Theme.
- È necessario verificare che il database Neo4j selezionato sia `ninjaDB`.
- Gli script contenuti in `create_relationships/` devono essere richiamati specificando il percorso della sottocartella, come mostrato nella procedura.
- In caso di errore, verificare prima i percorsi dei CSV, il caricamento del `.env`, le credenziali, le dipendenze Python e il nome del database.

## 9. Risultato finale

Al termine della procedura, il database Neo4j contiene il grafo del progetto NinjaDB, composto dalle entità principali, dagli Speedrun, dai Theme e dalle relazioni tra giochi, generi, franchise, collection, sviluppatori, piattaforme e speedrun.

Il database così popolato è pronto per l'esecuzione delle query Cypher e delle successive analisi delle prestazioni descritte nella relazione del progetto.