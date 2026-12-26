# NinjaDB – Neo4j: Setup ed esecuzione

Questa sezione descrive come configurare ed eseguire da zero la parte Neo4j del progetto NinjaDB.

La procedura comprende:
1. Preparazione dell'ambiente Python.
2. Download dei file CSV condivisi tramite Google Drive.
3. Configurazione delle credenziali.
4. Importazione dei nodi.
5. Importazione delle relazioni.
6. Verifica del database finale.

## 1. Struttura del progetto

La struttura delle cartelle prevista è la seguente:
```text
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

Il file `.env` deve invece rimanere nella root del progetto:

```text
homework2/.env
```

## 2. Download dei dataset

I file CSV necessari sono disponibili nella cartella Google Drive condivisa del progetto.

Prima di eseguire gli script:
1. Aprire la cartella Google Drive condivisa.
2. Scaricare i file CSV richiesti.
3. Copiarli nella cartella `homework2/neo4j/import/`.
4. Verificare che i nomi dei file corrispondano esattamente a quelli attesi dagli script.

### File CSV necessari

| File | Utilizzo |
|---|---|
| `games.csv` | Importazione dei nodi Game |
| `genres.csv` | Importazione dei nodi Genre |
| `franchises.csv` | Importazione dei nodi Franchise |
| `collections.csv` | Importazione dei nodi Collection |
| `neo4j_developers_v5.csv` | Importazione dei nodi Developer |
| `platform_mapping_final.csv` | Importazione dei nodi Platform |
| `speedruns.csv` | Importazione degli Speedrun |
| `speedrunners.csv` | Importazione degli Speedrunner |
| `categories.csv` | Importazione delle Category |
| `genres_games.csv` | Relazioni Game–Genre |
| `franchises_games.csv` | Relazioni Game–Franchise |
| `collections_games.csv` | Relazioni Game–Collection |
| `neo4j_game_developers_v5.csv` | Relazioni Game–Developer |
| `games_platforms_resolved.csv` | Relazioni Game–Platform |
| `speedrun_platforms_resolved.csv` | Relazioni Speedrun–Platform |

L'importazione dei Theme non richiede un ulteriore CSV: i dati vengono letti dalla collection MongoDB `games`.

## 3. Configurazione del file `.env`

Creare il file `.env` nella root `homework2/`.

Esempio di configurazione:

```env
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_USER=neo4j
NEO4J_PASSWORD=INSERIRE_PASSWORD_NEO4J
NEO4J_DATABASE=ninjaDB

MONGO_URI=INSERIRE_MONGO_URI
MONGO_DB=ninjaDB
MONGO_COLLECTION=games
```

Sostituire i valori di esempio con le credenziali e gli indirizzi effettivamente utilizzati.
## 4. Ordine di esecuzione
Tutti i comandi riportati di seguito devono essere eseguiti dalla cartella `homework2/neo4j/import/`.

```bash
cd homework2/neo4j/import
```
L'importazione dei dati in Neo4j deve seguire un ordine preciso, in modo da garantire che tutti i nodi necessari siano già presenti quando vengono create le relazioni.

La procedura è suddivisa in più fasi:
### Fase 1 – Importazione dei nodi delle entità principali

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
### Fase 2 – Importazione dei Game

Dopo aver importato le entità principali, eseguire:

```
python import_games.py
```

Questo script importa i nodi `Game`, che costituiscono l'entità centrale del grafo e saranno utilizzati per creare le relazioni con le altre entità.

### Fase 3 – Importazione degli Speedrun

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
### Fase 4 – Importazione dei Theme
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

### Fase 5 – Creazione delle relazioni tra Game ed entità principali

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

### Fase 6 – Importazione delle relazioni tra Speedrun e Platform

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
## 5. Verifica dell'importazione
Al termine dell'esecuzione, è possibile verificare la presenza dei nodi e delle relazioni direttamente da Neo4j Browser.
### Conteggio dei nodi

```cypher
MATCH (n)
RETURN labels(n) AS NodeType, count(n) AS Total
ORDER BY NodeType;
```

### Conteggio delle relazioni

```cypher
MATCH ()-[r]->()
RETURN type(r) AS RelationshipType, count(r) AS Total
ORDER BY RelationshipType;
```

### Visualizzazione di un esempio di grafo

```cypher
MATCH (g:Game)-[r]->(n)
RETURN g, r, n
LIMIT 50;
```

### Verifica delle relazioni degli Speedrun

```cypher
MATCH (g:Game)-[:HAS_SPEEDRUN]->(s:Speedrun)
OPTIONAL MATCH (s)-[:PERFORMED_BY]->(sr:Speedrunner)
OPTIONAL MATCH (s)-[:IN_CATEGORY]->(c:Category)
OPTIONAL MATCH (s)-[:ON_PLATFORM]->(p:Platform)
RETURN g, s, sr, c, p
LIMIT 50;
```
## 6. Note importanti

- Gli script devono essere eseguiti nell'ordine indicato.
- I CSV devono essere presenti nella cartella `neo4j/import/` prima di avviare gli script.
- Il file `.env` deve essere presente nella root del progetto.
- Le credenziali non devono essere condivise o caricate su repository pubblici.
- MongoDB deve essere disponibile durante l'importazione dei Theme.
- In caso di errore, verificare prima i percorsi dei CSV, il caricamento del `.env`, le credenziali e il nome del database.
## 7. Risultato finale

Al termine della procedura, il database Neo4j contiene il grafo del progetto NinjaDB, composto dalle entità principali, dagli Speedrun, dai Theme e dalle relazioni tra giochi, generi, franchise, collection, sviluppatori, piattaforme e speedrun.

Il database così popolato è pronto per l'esecuzione delle query Cypher e delle successive analisi delle prestazioni descritte nella relazione del progetto.
