# Relazione HW2 – [nome gruppo]

Componenti: [nome cognome, matricola]

## 1. Workload esteso

| ID  | Operazione                                                                                                                                                                                                                                                                                                                                                                                      | Tipo (R/W) | Frequenza stimata | Campi di filtro/ordinamento | Motivazione della stima (1 riga)                                                                                                                                                |
| --- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------- | ----------------- | --------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| OP1 | Recupera le 10 speedrun più veloci completate al 100% per un gioco e una categoria.                                                                                                                                                                                                                                                                                                             | R          | A                 |                             | È una funzionalità centrale della pagina di un gioco, consultata frequentemente dagli utenti per visualizzare le migliori prestazioni.                                          |
| OP2 | Calcola numero di run, tempo migliore e tempo medio per gioco e categoria, confrontandoli con le metriche del gioco.                                                                                                                                                                                                                                                                            | R          | B                 |                             | È un'analisi aggregata che richiede l'elaborazione delle run e l'integrazione con le metriche del catalogo, presumibilmente eseguita occasionalmente.                           |
| OP3 | Dato un giocatore, trovare altri giocatori che competono negli stessi giochi e nelle stesse categorie, confrontando i rispettivi tempi e individuando i rivali più competitvi.                                                                                                                                                                                                                  | R          | M                 |                             | È una funzionalità esplorativa che permette ai giocatori di confrontare le proprie prestazioni con quelle degli altri utenti e individuare potenziali rivali.                   |
| OP4 | Individuare giochi simili e confrontarne le metriche:** dato un gioco di riferimento, individuare altri giochi che condividono uno o più elementi tra generi, sviluppatori, franchise e temi, sfruttando gli attraversamenti delle relazioni nel grafo. Per i giochi individuati, confrontare le metriche di qualità e popolarità provenienti da Metacritic, OpenCritic, Steam e HowLongToBeat. | R          | B                 |                             | È un'operazione esplorativa che richiede l'attraversamento di diverse relazioni e il confronto delle metriche dei giochi individuati, presumibilmente eseguita occasionalmente. |

## 2. Modellazione a grafo (max 120 parole per elemento)


Diagramma: [file]

<!-- Ripetere la scheda seguente per ogni elemento del dominio. -->

Elemento del dominio 1 (es. Prodotto – Categoria):

Scelta (nodo / relazione / proprietà / label):

Alternativa scartata:

Operazioni che motivano la scelta:

Rischio al crescere dei dati (supernodi):


---
APPUNTI 

|Nodo|Identificativo|
|---|---|
|Game|`igdb_id`|
|Speedrun|`run_id`|
|Player|`player_id`|
|Category|`category_id`|
|Platform|`platform_id` o nome normalizzato|
|Region|`region_id` o nome normalizzato|
|Review|`review_id` oppure chiave deterministica|

**query creazione nodo**
1. GAME :
   ```cypher
    CREATE (g: Game {
		    igdb_id: INTEGER,
		    name: STRING,
		    first_release_date: DATE,
		    hltb_count_backlog: INTEGER,
		    hltb_count_retired: INTEGER,
		    hltb_count_comp: INTEGER,
		    hltb_count_total: INTEGER,
		    hltb_comp_main_med: INTEGER,
		    hltb_plus_med: INTEGER,
		    hltb_comp_100_med: INTEGER,
		    metacritic_score: FLOAT,
		    metacritic_score_count: INTEGER,
		    metacritic_user_score: FLOAT,
		    metacritic_user_score_count: INTEGER,
		    steam_positive_ratio: INTEGER,
		    steam_total_positive: INTEGER,
		    steam_total_negative: INTEGER,
		    steam_total_reviews: INTEGER,
		    opencritic_average_score: FLOAT,
		    opencritic_reviews_count: INTEGER		    
			}
		)
    
   ```
2. THEME:
   ```cypher
   CREATE (t: Theme {name: STRING } )
   ```
3. GENRE:
   ```cypher
   CREATE (g: Genre {name: STRING })
   ```
4. PLATFORM:
   ```cypher
   CREATE (p: Platform {name: STRING})
   ```
5. COLLECTION
   ```cypher
   CREATE (c: Collection {name: STRING})
   ```
6. FRANCHISE
   ```cypher
   CREATE (f: Franchise {name: STRING})
   ```
7. DEVELOPER
   ```cypher
   CREATE (d: Developer {name: STRING})
   ```
8. REVIEW:
   ```cypher
   CREATE (r: Review{
			   id: STRING,
			   source_type: STRING (critic o user),
			   author: STRING,
			   publication_name: STRING,
			   source: STRING,
			   score: FLOAT,
			   text: STRING,
	   }
   )
   ```
   nota sulle reviews: con _id da games si pososno recperare le pubblicazion, si potrebbe considerare_, anche platform????
9. SPEEDRUN
```cypher
CREATE (s: Speedrun{
			run_id: STRING,
			primary_time_s: FLOAT,
			video_url: STRING (url yt),
			date: DATE,
			emulated: BOOLEAN,
	}
)
```
10. SPEEDRUNNER
   ```cypher
   CREATE (s: Speedrunner{player_id: STRING})
   ```
11. REGION
    ```cypher
    CREATE (r:Region {
			    id: STRING,
			    name: STRING
			}
		)
    ```
12. CATEGORY
    ```cypher
    CREATE (c: Category {category_id: STRING, name: STRING})
    ```
    l'id per lacategory è da lasciare per preservare la distinzione orginale su mongodb e del sito soeedrun e inoltre è più facile per i cofnronti.

**modellazione delle relazioni** GAME
1. `CREATE (g1: Game) -[:HAS_GENRE]->(g2: Genre)`
2. `CREATE (g1:Game) -[:HAS_THEME]->(t:Theme)`
3. `CREATE (g1:Game) -[:BELONGS_TO]->(f:Franchise)`
4. `CREATE (g1:Game) -[:DEVELOPED_BY]->(d:Developer)`
5. `CREATE (g1:Game) -[:AVAILABLE_ON]->(p: Platform)`
6. `CREATE (g1:Game) -[:IN_COLLECTION]->(c: Collection)`
7. `CREATE (g1:Game) -[:HAS_REVIEW]->(r: Review)`
8. `CREATE (g1: Game)-[:HAS_SPEEDRUN]->(s: Speedrun)`

**modellazione relazioni SPEEDRUN**
1. `CREATE (s1:Speedrun) -[:PERFORMED_BY]->(p: Speedrunner)`
2. `CREATE (s1:Speedrun) -[:IN_CATEGORY]->(c: Category)`
3. `CREATE (s1:Speedrun) -[:ON_PLATFORM]->(p: Platform)`
4. `CREATE (s:Speedrun) -[:IN_REGION]->(r: Region)`

**modellazione relazioni SPEEDRUNNER/PLAYER**
1. `CREATE (s:Speedrunner) -[: IN_REGION]->(r: Region)`
-------------------------------------------

Corrispondenza tra i modelli:

| Elemento MongoDB | Elemento Neo4j | Cosa cambia |
|------------------|----------------|-------------|
| | | |

## 3. Import (max 100 parole)

| Nodo/relazione | Numero di nodi/relazioni |
|----------------|--------------------------|
| | |

Eventuali trasformazioni e dati persi o duplicati:

## 4. Vincoli e indici

Vincoli definiti:

Cosa garantiva $jsonSchema e ora non è più garantito, e come lo si compensa:

| Indice | OP che lo usano | Neo4j Operatore prima → dopo | db hits prima → dopo | ms prima → dopo | File PROFILE |
|--------|-----------------|------------------------------|----------------------|-----------------|--------------|
| | | | | | |

## 5. Query in Cypher

| OP | File MongoDB | File Cypher | Più semplice da scrivere e perché (1 riga) |
|----|--------------|-------------|--------------------------------------------|
| | | | |

## 6. Analisi comparativa (max 600 parole)

### Somiglianze

### Differenze

### Esempi

### Vantaggi e limiti

### Prestazioni delle query

### Un'idea diffusa smentita o ridimensionata dai nostri dati

## 7. Riflessione critica e uso dell'AI (max 250 parole)

Parti in cui è stata usata l'AI:

Un suggerimento rifiutato e perché:

Cosa cambieremmo nel modello MongoDB dell'homework 1:
