# Relazione HW2 – [NinjaDB
Componenti: [Rosa Passaro, IE22700227, Omar Silano IE22700120, Antonio Vitale IE22700259]

## 1. Workload esteso

| ID  | Operazione                                                                                                                                                                                                                                                                                                                                                                                   | Tipo (R/W) | Frequenza stimata | Campi di filtro/ordinamento                                                                                                                                                                                 | Motivazione della stima (1 riga)                                                                                                                              |
| --- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------- | ----------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| OP1 | Recupera le 10 speedrun più veloci completate ad any% per un gioco e una categoria.                                                                                                                                                                                                                                                                                                          | R          | A                 | `Game.igdb_id`, `Category.name` (categoria Any%), `Speedrun.primary_time_s` (ordinamento crescente).                                                                                                        | È una funzionalità centrale della pagina di un gioco, consultata frequentemente dagli utenti per visualizzare le migliori prestazioni.                        |
| OP2 | Calcola numero di run, tempo migliore e tempo medio per gioco e categoria, confrontandoli con le metriche del gioco.                                                                                                                                                                                                                                                                         | R          | B                 | `Speedrun.igdb_id`, `Speedrun.category_id` (raggruppamento); `Speedrun.primary_time_s` (filtro e aggregazioni); `n_runs` (ordinamento decrescente).                                                         | È un'analisi aggregata che richiede l'elaborazione delle run e l'integrazione con le metriche del catalogo, presumibilmente eseguita occasionalmente.         |
| OP3 | Dato un giocatore, trovare altri giocatori che competono negli stessi giochi e nelle stesse categorie, confrontando i rispettivi tempi e individuando i rivali più competitvi.                                                                                                                                                                                                               | R          | M                 | `Speedrunner.player_id` (giocatore di riferimento); `Speedrun.primary_time_s` (filtro e confronto); `Game.igdb_id` e `Category.category_id` (raggruppamento); `x_runs` e `time_difference` (ordinamento).   | È una funzionalità esplorativa che permette ai giocatori di confrontare le proprie prestazioni con quelle degli altri utenti e individuare potenziali rivali. |
| OP4 | Dato un gioco di riferimento, individuare i 20 giochi più simili sulla base delle caratteristiche condivise. Per ciascun gioco, calcolare un punteggio di similarità e ricercare il percorso più breve che lo collega al gioco di riferimento. Infine, confrontare i giochi attraverso le metriche di qualità, popolarità e durata di gioco (Metacritic, OpenCritic, Steam e HowLongToBeat). | R          | B                 | <br>`Game.title`; relazioni `HAS_GENRE`, `HAS_THEME`, `DEVELOPED_BY`, `BELONGS_TO_FRANCHISE`; `similarita` (ordinamento DESC); `distanza` (ordinamento ASC); metriche Metacritic, OpenCritic, Steam e HLTB. | <br>È un'operazione esplorativa che individua giochi con caratteristiche condivise e ne confronta le metriche, presumibilmente eseguita occasionalmente.<br>  |

## 2. Modellazione a grafo (max 120 parole per elemento)
**1.NODO GAME**
	**Scelta:** Nodo con label `Game`, identificato univocamente da `igdb_id`. Le informazioni anagrafiche e le metriche (titolo, data di uscita, punteggi e dati HLTB/Steam) sono memorizzate come proprietà.
	**Alternativa scartata:** Incorporare tutte le informazioni correlate nel nodo. Questa soluzione renderebbe meno immediati gli attraversamenti tra giochi, generi, piattaforme e sviluppatori.
	**Operazioni che motivano la scelta:** OP1, OP2, OP3 e OP4.
	**Rischio al crescere dei dati:** I nodi Game possono avere molte relazioni verso altre entità. In particolare, sono stati osservati giochi associati a numerosi franchise: gli attraversamenti su queste relazioni possono diventare più costosi.
	
**2. NODO SPEEDRUN**
    **Scelta:** Nodo con label `Speedrun`, identificato univocamente da  `run_id`.  Le proprieà riguardano esclusivamente la singola run e come relazioni sono state utlizzate quelel verse il giocatore, la categoria e la piattaforma di gioco.
    **Alternativa Scartata**: Incorporare anche le relazioni avrebbe reso il diagramma meno leggibile e soprattutto non si sfrutterebbero i vantaggi di Neo4j.
	**Operazioni che motivano la scelta:** OP1, OP2, OP3.
	 **Rischio al crescere dei dati**
	 
**3. NODO SPEEDRUNNER**
	**Scelta:** Nodo con label `Speedrunner`, identificato tramite `player_id`. Rappresenta il giocatore che ha effettuato una o più speedrun ed è collegato alle run tramite `PERFORMED_BY`.
	**Alternativa scartata:** Memorizzare il giocatore come semplice proprietà di `Speedrun`, duplicando le informazioni nelle diverse run dello stesso utente.
	**Operazioni che motivano la scelta:** OP3, che richiede di individuare giocatori che competono negli stessi giochi e categorie.
	**Rischio al crescere dei dati:** I giocatori molto attivi possono essere collegati a numerose speedrun, diventando nodi con molte relazioni. Gli attraversamenti dovranno quindi essere limitati ai giochi e alle categorie di interesse.
	
**4. NODO CATEGORY**
	**Scelta:** Nodo con label `Category`, identificato univocamente da `category_id`. Il nome della categoria è memorizzato come proprietà. Ogni speedrun è collegata alla propria categoria tramite `IN_CATEGORY`.
	**Alternativa scartata:** Memorizzare il nome e l'identificativo della categoria direttamente in ogni speedrun, duplicando le informazioni tra le run appartenenti alla stessa categoria.
	**Operazioni che motivano la scelta:** OP1, OP2 e OP3, che richiedono filtri, classifiche e aggregazioni per categoria.
	**Rischio al crescere dei dati:** Le categorie più utilizzate possono essere collegate a moltissime speedrun, aumentando il numero di relazioni da attraversare.
	
**5. NODO PLATFORM**
	**Scelta:** Nodo con label `Platform`, identificato tramite `canonical_name`. Contiene anche gli identificativi e i nomi provenienti dalle fonti IGDB e Speedrun.com, oltre alle informazioni sulle periferiche. È collegato a Game tramite `AVAILABLE_ON` e a Speedrun tramite `ON_PLATFORM`.
	**Alternativa scartata:** Mantenere piattaforme separate per ciascuna fonte, oppure memorizzarle come semplici stringhe nei giochi e nelle run, impedendo di unificare le piattaforme equivalenti.
	**Operazioni che motivano la scelta:** OP1, OP2, OP3 e OP4.
	**Rischio al crescere dei dati:** Le piattaforme più diffuse possono diventare nodi con molte relazioni verso giochi e speedrun.
	
**6. NODO DEVELOPER**
	**Scelta:** Nodo con label `Developer`, identificato univocamente tramite `company_id`. Il nome dell'azienda è memorizzato come proprietà. I giochi sono collegati agli sviluppatori tramite `DEVELOPED_BY`.
	**Alternativa scartata:** Conservare gli sviluppatori come array di stringhe nei giochi, soluzione che può generare ambiguità in presenza di aziende con nomi uguali e rende meno immediati i confronti tra giochi dello stesso sviluppatore.
	**Rischio al crescere dei dati:** Gli sviluppatori molto prolifici possono essere collegati a numerosi giochi, aumentando il numero di relazioni da attraversare.
	
**7. NODO FRANCHISE**
	**Scelta:** Nodo con label `Franchise`, identificato tramite il nome. Rappresenta una saga o un universo videoludico condiviso da più giochi. Il collegamento con Game è realizzato tramite `BELONGS_TO_FRANCHISE`.
	**Alternativa scartata:** Mantenere i franchise come array di stringhe nel documento Game, rendendo meno immediato individuare e confrontare tutti i giochi appartenenti alla stessa saga.
	**Rischio al crescere dei dati:** I franchise molto estesi possono essere collegati a numerosi giochi. Anche alcuni nodi Game possono avere molte relazioni di questo tipo, come osservato nel database.
	
**8. NODO COLLECTION**
	**Scelta:** Nodo con label `Collection`, identificato tramite il nome. Rappresenta un insieme di giochi raggruppati in una collezione ed è collegato ai giochi tramite `BELONGS_TO_COLLECTION`.
	**Alternativa scartata:** Conservare le collezioni come array di stringhe all'interno di Game, duplicando i nomi e rendendo meno diretti i raggruppamenti tra titoli appartenenti alla stessa collezione.
	**Rischio al crescere dei dati:** Una collezione molto ampia può essere collegata a numerosi giochi, aumentando il numero di relazioni da attraversare.
	
**9. NODO GENRE**
	**Scelta:** Nodo con label `Genre`, identificato tramite il nome. Rappresenta il genere videoludico di un gioco ed è collegato a Game tramite `HAS_GENRE`.
	**Alternativa scartata:** Mantenere i generi come array di stringhe nel documento Game, soluzione che richiederebbe elaborazioni aggiuntive per individuare giochi con generi condivisi.
	**Operazioni che motivano la scelta:** OP4, che prevede l'individuazione di giochi simili attraverso la condivisione di caratteristiche.
	**Rischio al crescere dei dati:** I generi più comuni possono essere collegati a moltissimi giochi, diventando nodi con un elevato numero di relazioni.
	
**10. NODO THEME**
	**Scelta:** Nodo con label `Theme`, identificato tramite il nome. Rappresenta il tema narrativo o di gameplay associato a un gioco ed è collegato a Game tramite `HAS_THEME`.
	**Alternativa scartata:** Conservare i temi come array di stringhe nel documento Game, rendendo meno immediata la ricerca dei giochi che condividono gli stessi temi.
	**Operazioni che motivano la scelta:** OP4, che utilizza gli elementi condivisi tra giochi per individuare titoli simili.
	**Rischio al crescere dei dati:** I temi molto ricorrenti possono diventare nodi con molte relazioni verso Game, aumentando il costo degli attraversamenti.

**DIAGRAMMA DEL MODELLO NEO4J**
![[Pasted image 20261216213743.png]]

## Corrispondenza tra i modelli:

| Elemento MongoDB                          | Elemento Neo4j corrispondente                         | Cosa cambia                                                                                                                                             |
| ----------------------------------------- | ----------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Documento `games`                         | Nodo `Game`                                           | Ogni documento diventa un nodo identificato da `igdb_id`.                                                                                               |
| `games.igdb`                              | Proprietà di `Game`                                   | I dati anagrafici, come nome e data di uscita, vengono estratti dal sotto-documento e memorizzati direttamente nel nodo.                                |
| `games.hltb`                              | Proprietà di `Game`                                   | Le metriche HLTB vengono appiattite in proprietà, ad esempio `hltb_count_backlog` e `hltb_comp_main_med`.                                               |
| `games.metacritic`                        | Proprietà di `Game`                                   | I punteggi e il numero di valutazioni diventano proprietà del nodo, come `metacritic_score` e `metacritic_user_score`.                                  |
| `games.steam`                             | Proprietà di `Game`                                   | Le metriche Steam vengono trasformate in proprietà, ad esempio `steam_positive_ratio` e `steam_total_reviews`.                                          |
| `games.opencritic`                        | Proprietà di `Game`                                   | Il punteggio medio e il numero di recensioni diventano proprietà del nodo Game.                                                                         |
| `games.igdb.genres`                       | Nodi `Genre` e relazioni `HAS_GENRE`                  | L'array di stringhe viene sostituito da nodi riutilizzabili, collegati ai giochi tramite relazioni.                                                     |
| `games.igdb.themes`                       | Nodi `Theme` e relazioni `HAS_THEME`                  | Ogni tema diventa un nodo autonomo, condivisibile tra più giochi.                                                                                       |
| `games.igdb.platforms`                    | Nodi `Platform` e relazioni `AVAILABLE_ON`            | I nomi delle piattaforme vengono normalizzati e collegati ai giochi.                                                                                    |
| `games.igdb.developers`                   | Nodi `Developer` e relazioni `DEVELOPED_BY`           | Le stringhe vengono sostituite da nodi identificati tramite `company_id`, recuperato da IGDB per distinguere aziende omonime.                           |
| `games.igdb.franchises`                   | Nodi `Franchise` e relazioni `BELONGS_TO_FRANCHISE`   | Gli elementi dell'array diventano nodi autonomi collegati ai giochi.                                                                                    |
| `games.igdb.collections`                  | Nodi `Collection` e relazioni `BELONGS_TO_COLLECTION` | Le collezioni diventano entità riutilizzabili, collegate ai giochi.                                                                                     |
| Documento `speedruns`                     | Nodo `Speedrun`                                       | Ogni documento diventa un nodo identificato da `run_id`, con proprietà relative al tempo, alla data, al video e all'emulazione.                         |
| `speedruns.game_id` / `speedruns.igdb_id` | Nodo `Game` e relazione `HAS_SPEEDRUN`                | Il riferimento al gioco viene trasformato in un collegamento diretto tra Game e Speedrun.                                                               |
| `speedruns.player_id`                     | Nodo `Speedrunner` e relazione `PERFORMED_BY`         | Il riferimento al giocatore diventa un nodo autonomo, identificato da `player_id`.                                                                      |
| `speedruns.category_id`                   | Nodo `Category` e relazione `IN_CATEGORY`             | La categoria diventa un'entità autonoma, identificata dal suo ID originale.                                                                             |
| `speedruns.platform_id`                   | Nodo `Platform` e relazione `ON_PLATFORM`             | La piattaforma della run viene collegata al nodo Platform condiviso con i giochi.                                                                       |
| `leaderboards.top_runs`                   | Nodi `Speedrun` e relative relazioni                  | Le run contenute nell'array vengono rappresentate come nodi autonomi. Non viene mantenuto un nodo Leaderboard separato.                                 |
| `leaderboards.total_runs`                 | Nessuna corrispondenza diretta                        | Il conteggio non viene conservato come proprietà di un nodo Leaderboard: può essere ricalcolato interrogando le Speedrun collegate a gioco e categoria. |
Nel modello MongoDB le informazioni correlate sono prevalentemente organizzate in documenti, sotto-documenti e array. Nel modello Neo4j, invece, le entità principali vengono rappresentate come nodi autonomi e le associazioni diventano relazioni esplicite.

La trasformazione più significativa riguarda gli array di stringhe presenti nel documento `Game`: generi, temi, piattaforme, sviluppatori, franchise e collezioni non sono più semplici valori incorporati, ma entità condivisibili tra più giochi. Questo consente di individuare direttamente le entità comuni attraverso gli attraversamenti del grafo.

Anche le speedrun vengono rappresentate individualmente, evitando di incorporare tutte le run nel nodo Game. Le metriche descrittive del gioco, invece, rimangono proprietà del nodo, senza introdurre nodi aggiuntivi non necessari.

**Scelte di modellazione: Platform e Developer**
Per quanto riguarda `Platform`, è stata adottata una strategia di normalizzazione dei nomi provenienti da IGDB e Speedrun.com, creando un nodo unico identificato da `canonical_name`. Le proprietà `igdb_names` e `speedrun_names` conservano i nomi originali delle due fonti, mentre `peripherals` raccoglie le periferiche associate. Questa scelta permette di rappresentare la stessa piattaforma attraverso un'unica entità condivisa, collegata sia ai giochi tramite `AVAILABLE_ON` sia alle speedrun tramite `ON_PLATFORM`, evitando duplicazioni e facilitando i confronti tra le due fonti.
Per `Developer`, invece, si è scelto di utilizzare `company_id` come identificatore univoco, anziché il solo nome dell'azienda. In questo modo è possibile distinguere sviluppatori con denominazioni uguali o simili, mantenendo un riferimento stabile all'identificativo originale di IGDB. I nodi `Developer` sono collegati ai giochi tramite `DEVELOPED_BY`, una relazione che conserva anche informazioni sulla corrispondenza tra i nomi delle diverse fonti, come `source_name`, `matched_company_name` e `match_status`.

## 3. Import (max 100 parole)
L’importazione è stata realizzata tramite script Python, utilizzando file CSV intermedi e il driver Neo4j. I documenti della collezione `games` sono stati trasformati in nodi `Game` e i relativi array in nodi distinti collegati tramite relazioni. Le speedrun sono state importate come nodi autonomi, collegati a giochi, giocatori, categorie e piattaforme. Sono stati normalizzati i valori condivisi tra le fonti e utilizzati vincoli di unicità e `MERGE` per evitare duplicazioni. I dati non rappresentati nel modello, come le recensioni, non sono stati importati come nodi autonomi.

**Conteggi del database**

| Nodo/relazione        | Numero di nodi/relazioni |
| --------------------- | ------------------------ |
| Game                  | 386544                   |
| Genre                 | 23                       |
| Theme                 | 22                       |
| Platform              | 290                      |
| Developer             | 66212                    |
| Franchise             | 2577                     |
| Collection            | 11340                    |
| Speedrun              | 3711181                  |
| Speedrunner           | 375789                   |
| Category              | 107928                   |
| HAS_GENRE             | 652893                   |
| HAS_THEME             | 331881                   |
| AVAILABLE_ON          | 541316                   |
| DEVELOPED_BY          | 287882                   |
| BELONGS_TO_FRANCHISE  | 35505                    |
| BELONGS_TO_COLLECTION | 55545                    |
| HAS_SPEEDRUN          | 3711181                  |
| PERFORMED_BY          | 3711181                  |
| IN_CATEGORY           | 3711181                  |
| ON_PLATFORM           | 3635022                  |
| **Totale nodi**       | **4.661.906**            |
| **Totale relazioni**  | **16.673.587**           |
**query verifica numero di nodi** 
```
MATCH (n)
UNWIND labels(n) AS label
RETURN label, count(*) AS numero_nodi
ORDER BY label;

```

**query verifica relazioni per tipo**
```

MATCH ()-[r]->()
RETURN type(r) AS tipo_relazione, count(*) AS numero_relazioni
ORDER BY tipo_relazione;
```

**Eventuali trasformazioni e dati persi o duplicati**
Durante la migrazione sono state effettuate alcune trasformazioni per adattare i dati al modello a grafo. Gli array presenti nei documenti MongoDB, come generi, temi, piattaforme, sviluppatori, franchise e collezioni, sono stati trasformati in nodi distinti collegati ai giochi tramite apposite relazioni. Per evitare duplicazioni, sono stati utilizzati `MERGE` e vincoli di unicità, basati sugli identificativi o sui nomi normalizzati delle entità. In particolare, le piattaforme provenienti da IGDB e Speedrun.com sono state ricondotte a un nome canonico comune, mentre per gli sviluppatori sono stati utilizzati gli identificativi aziendali di IGDB per distinguere eventuali omonimie. Alcune informazioni del modello MongoDB, come i documenti delle recensioni e le aggregazioni delle leaderboard, non sono state trasferite come entità autonome nel grafo. Inoltre, le associazioni prive di corrispondenza tra i nodi importati non sono state create.

## 4. Vincoli e indici
Durante la fase di importazione sono stati definiti 10 vincoli di unicità, uno per ciascuna label del modello. Ogni vincolo garantisce che la proprietà identificativa scelta non assuma valori duplicati tra i nodi della stessa label. In particolare, sono stati utilizzati identificativi provenienti dalle fonti originali, come `igdb_id`, `company_id`, `run_id` e `player_id`, oppure nomi normalizzati per entità come `Genre`, `Theme`, `Franchise` e `Collection`. Per `Platform` è stato utilizzato `canonical_name`. Questi vincoli permettono di mantenere l'identità delle entità ed evitare la creazione di nodi duplicati durante le successive importazioni.
Oltre ai vincoli di unicità, Neo4j ha creato i relativi indici RANGE sulle proprietà identificative dei nodi. Sono quindi presenti 10 indici RANGE, associati ai rispettivi vincoli UNIQUE. Il database dispone inoltre di due indici LOOKUP, uno per i nodi e uno per le relazioni, utilizzati per velocizzare la ricerca delle entità in base alle label e ai tipi di relazione.

| Nome indice                      | Label / tipo | Proprietà        | Tipologia      | Stato  |
| -------------------------------- | ------------ | ---------------- | -------------- | ------ |
| `category_category_id_unique`    | Category     | `category_id`    | RANGE (UNIQUE) | ONLINE |
| `collection_name_unique`         | Collection   | `name`           | RANGE (UNIQUE) | ONLINE |
| `developer_company_id_unique`    | Developer    | `company_id`     | RANGE (UNIQUE) | ONLINE |
| `franchise_name_unique`          | Franchise    | `name`           | RANGE (UNIQUE) | ONLINE |
| `game_igdb_id_unique`            | Game         | `igdb_id`        | RANGE (UNIQUE) | ONLINE |
| `game_title_idx`                 | Game         | `title`          | RANGE          | ONLINE |
| `genre_name_unique`              | Genre        | `name`           | RANGE (UNIQUE) | ONLINE |
| `platform_canonical_name_unique` | Platform     | `canonical_name` | RANGE (UNIQUE) | ONLINE |
| `speedrun_run_id_unique`         | Speedrun     | `run_id`         | RANGE (UNIQUE) | ONLINE |
| `speedrunner_player_id_unique`   | Speedrunner  | `player_id`      | RANGE (UNIQUE) | ONLINE |
| `theme_name_unique`              | Theme        | `name`           | RANGE (UNIQUE) | ONLINE |
| `index_460996c0`                 | Nodi         | —                | LOOKUP         | ONLINE |
| `index_1b9dcc97`                 | Relazioni    | —                | LOOKUP         | ONLINE |
Sono presenti 10 vincoli NODE_PROPERTY_UNIQUENESS 
- `Category.category_id`
- `Collection.name`
- `Developer.company_id`
- `Franchise.name`
- `Game.igdb_id`
- `Genre.name`
- `Platform.canonical_name`
- `Speedrun.run_id`
- `Speedrunner.player_id`
- `Theme.name`
### **Cosa garantiva MongoDB e cosa cambia in Neo4j**

|Garanzia di `$jsonSchema`|Esempio concreto|Situazione in Neo4j|
|---|---|---|
|Presenza dei campi obbligatori|`games.igdb`, `reviews.score`, `speedruns.primary_time_s`|Non garantita in generale|
|Tipi di dato|`igdb_id` intero, `primary_time_s` numerico|Non garantiti dai vincoli attuali|
|Valori minimi e massimi|Punteggi tra 0 e 100, tempi non negativi|Non garantiti|
|Lunghezza minima|Titolo e chiavi di join non vuoti|Non garantita|
|Formati e pattern|Date e `join_key` normalizzati|Non garantiti|
|Valori ammessi|`source` tra `steam`, `metacritic`, `opencritic`, `unknown`|Non garantiti|
|Struttura degli array|`top_runs` con almeno 1 e massimo 10 elementi|Non garantita|
|Struttura dei sotto-documenti|Presenza e tipo dei campi interni a `igdb`, `score` e `game`|Non garantita nello stesso modo|
**Cosa è ancora garantito in Neo4j?**

I 10 vincoli `NODE_PROPERTY_UNIQUENESS` impediscono duplicati sulle proprietà identificative dei nodi, per esempio `Game.igdb_id`, `Speedrun.run_id` e `Category.category_id`. Non sostituiscono però i controlli di tipo, intervallo o obbligatorietà dello schema MongoDB.
## Indici usati per le operazioni

| Indice                                                         | OP che lo usano | Neo4j Operatore prima → dopo                                                                                                              | db hits prima → dopo | ms prima → dopo<br>(operatore di ricerca) | File PROFILE                                                    |
| -------------------------------------------------------------- | --------------- | ----------------------------------------------------------------------------------------------------------------------------------------- | -------------------- | ----------------------------------------- | --------------------------------------------------------------- |
| `category_name_idx` su `Category(name)` *(testato e scartato)* | OP1             | `NodeUniqueIndexSeek` su `Game(igdb_id)` + `Filter` su `Category(name)` → invariato (`NodeUniqueIndexSeek` su `Game(igdb_id)` + `Filter`) | `8056` → `8056`      | `9,36 ms` → `9,36 ms`                     | `profile/OP1_before_indexes.txt`, `profile/OP1_after_index.txt` |
| `game_title_idx` su `Game(title)`                              | OP4             | `NodeByLabelScan` → `NodeIndexSeek`                                                                                                       | 1.023.037 → 249.950  | 144,231 → 0,223                           | `profile/op4_before.txt, profile/op4_after.txt`                 |


Per **OP1** è stato testato un indice su `Category(name)` motivato dal filtro `c.name = "Any%"`. Confrontando i piani `PROFILE` prima e dopo la creazione dell'indice, il Query Planner continua a selezionare come unico punto di ingresso il vincolo univoco `game_igdb_id_unique`, lasciando invariati sia i **8.056 db hits** sia il tempo di esecuzione (**9,36 ms**). Poiché in Neo4j gli indici accelerano solo la ricerca dei nodi iniziali e non gli attraversamenti locali, l'indice `category_name_idx` è stato rimosso.

Per OP4 è stato testato un indice RANGE sulla proprietà `title` del nodo `Game`, utilizzata per individuare il gioco di riferimento. Prima della sua creazione, Neo4j utilizzava un operatore `NodeByLabelScan`, che esaminava tutti i 386.544 nodi Game, seguito da un filtro sul titolo. Dopo la creazione dell'indice `game_title_idx`, il piano utilizza un `NodeIndexSeek`, che individua il nodo di riferimento con soli 2 DB Hits.

I DB Hits complessivi della query sono passati da 1.023.037 a 249.950, con una riduzione di circa il 75,6%. Il tempo riportato dall'operatore di ricerca iniziale è passato da 144,231 ms a 0,223 ms; questi valori si riferiscono al singolo operatore e non al tempo totale della query. La memoria allocata è rimasta invariata, pari a 33.871.776 byte. L'indice è stato quindi mantenuto perché ha ridotto il costo della ricerca del gioco di riferimento e gli accessi complessivi al database.
## 5. Query in Cypher

| OP  | File MongoDB                          | File Cypher                                                              | Più semplice da scrivere e perché (1 riga)                                                                                                                                                                                                                       |
| --- | ------------------------------------- | ------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| OP1 | `/homework1/queries/op1_query.js`     | `/homework2/neo4j/queries/op1.cypher`                                    | MongoDB, perché legge con una `findOne` un array `top_runs` già ordinato, mentre Cypher deve attraversare le relazioni e ordinare le run.                                                                                                                        |
| OP2 | `/homework1/queries/op3_aggregate.js` | `/homework2/neo4j/queries/op2.cypher`                                    | Cypher, perché permette di attraversare direttamente le relazioni e aggregare i dati tramite `WITH`, mentre MongoDB richiede una pipeline con più stage e un `$lookup` per recuperare le informazioni dei giochi.                                                |
| OP3 | `/homework2/mongodb/op3.js`           | `/homework2/neo4j/queries/op3.cypher` + `/homework2/queries/op3b.cypher` | Cypher, perché le relazioni tra giocatori, run, giochi e categorie sono esplicite; MongoDB richiede diversi `$lookup` e raggruppamenti.                                                                                                                          |
| OP4 | `homework2/mongodb/op4.js`            | `/homework2/neo4j/queries/op4.cypher`                                    | Cypher, perché permette di confrontare direttamente i generi e i temi condivisi tramite gli attraversamenti delle relazioni e di calcolare il punteggio di similarità con aggregazioni; MongoDB richiede un `$lookup` e l'uso di `$setIntersection` sugli array. |

## 6. Analisi comparativa (max 600 parole)
### Analisi con OP1
#### Somiglianze
Entrambi i database individuano i primi dieci speedrun della categoria Any% di _Marvel's Spider-Man_, ordinandoli per tempo crescente. I risultati coincidono: il miglior tempo è di 10.645 secondi, registrato il 17 marzo 2026 su PlayStation 5 Pro. I primi due record appartengono allo stesso giocatore e utilizzano la medesima piattaforma; tutti i dieci risultati indicano run non emulate. MongoDB restituisce inoltre il numero totale di run della categoria, pari a 137, informazione non inclusa nell'output Cypher.

#### Differenze
La differenza principale riguarda il modo in cui i risultati vengono ottenuti: MongoDB legge un documento `leaderboards` già materializzato, contenente la classifica e il totale delle run; Neo4j ricostruisce invece la classifica attraversando le relazioni tra gioco, speedrun, categoria, giocatore e piattaforma. Questo rende la query Cypher più articolata sul piano degli attraversamenti, ma esplicita le connessioni tra le entità.

In Neo4j, invece, la query parte dal nodo `Game` e attraversa le relazioni `HAS_SPEEDRUN` e `IN_CATEGORY` per individuare le run del gioco e della categoria richiesti. Recupera inoltre i dati dei giocatori e delle piattaforme tramite `PERFORMED_BY` e `ON_PLATFORM`, ordina le run in base al tempo e seleziona le prime dieci.

#### Esempi 
Per _Marvel's Spider-Man_ nella categoria Any%, entrambi i database restituiscono lo stesso miglior speedrun: **10.645 secondi**, registrato il 17 marzo 2026 su PlayStation 5 Pro. La classifica dei primi dieci risultati coincide, mentre MongoDB fornisce anche il totale di 137 run disponibili nella categoria.
#### Vantaggi e limiti
MongoDB offre una query più semplice e diretta, grazie alla presenza di un documento leaderboard già preparato. Questa scelta riduce il lavoro necessario in fase di lettura, ma richiede di mantenere aggiornati i dati aggregati quando cambiano le speedrun.

Neo4j rappresenta invece le associazioni tra giochi, run, giocatori e piattaforme in modo esplicito. La query è più articolata perché deve attraversare le relazioni, recuperare le informazioni collegate e ordinare le run, ma non richiede di memorizzare preventivamente una classifica duplicata.

#### Prestazioni
In MongoDB, senza un indice dedicato, la query eseguiva una scansione completa della collezione `leaderboards`, esaminando 34.051 documenti e impiegando 116 ms. Con l'indice composto su `igdb_id` e `category_name`, il piano è passato a `IXSCAN` seguito da `FETCH`, esaminando una sola chiave e un solo documento, con un tempo di 3 ms.

In Neo4j, prima dell'indicizzazione, la ricerca del gioco utilizzava `NodeByLabelScan`, esaminando 386.544 nodi Game. Con il vincolo univoco su `Game.igdb_id`, il piano utilizza `NodeUniqueIndexSeek`: i DB Hits totali sono passati da 780.284 a 7.197, con una riduzione di circa il 99,1%. Le metriche interne dei due database non sono direttamente confrontabili.

#### Un'idea diffusa smentita o ridimensionata dai nostri dati
I risultati mostrano che la rappresentazione a grafo non è automaticamente più efficiente per ogni operazione. In questo caso MongoDB beneficia di una classifica già materializzata nel documento leaderboard, mentre Neo4j deve ricostruirla attraversando le relazioni. Entrambi i sistemi migliorano sensibilmente con indici adeguati, ma la scelta del modello e la preparazione dei dati incidono in modo determinante sulle prestazioni.
### Analisi con OP4
#### Somiglianze
Per OP4, entrambe le soluzioni individuano i 20 giochi più simili a un gioco di riferimento, in questo caso _Baldur's Gate II: Shadows of Amn_. La similarità viene calcolata considerando il numero di generi e temi condivisi, escludendo il gioco stesso dai risultati. Entrambe restituiscono inoltre le metriche di qualità e popolarità disponibili, provenienti da Metacritic, OpenCritic, Steam e HowLongToBeat.
#### Differenze
La differenza principale riguarda il modo in cui vengono rappresentate e recuperate le informazioni. In MongoDB generi e temi sono array incorporati nei documenti: la query utilizza un `$lookup` sulla stessa collezione `games` e l'operatore `$setIntersection` per individuare gli elementi condivisi. Il punteggio viene poi calcolato sommando le dimensioni degli array risultanti.

In Neo4j, invece, generi e temi sono rappresentati come nodi collegati ai giochi tramite le relazioni `HAS_GENRE` e `HAS_THEME`. La query raggiunge i giochi simili attraverso questi collegamenti, conta le entità condivise e somma i punteggi ottenuti per generi e temi.
#### Esempi
Nel caso analizzato, i risultati MongoDB mostrano giochi che condividono con il riferimento il genere `Role-playing (RPG)` e il tema `Fantasy`, ottenendo un punteggio di similarità pari a 2. La query restituisce anche le metriche disponibili per ciascun gioco, che possono variare in base alla presenza dei dati nella collezione.
#### Vantaggi e limiti
MongoDB permette di lavorare direttamente sugli array già presenti nei documenti, mantenendo compatta la struttura dei dati. Tuttavia, il confronto con tutti gli altri giochi tramite `$lookup` comporta una scansione estesa della collezione. Neo4j rende più naturale esprimere le relazioni tra giochi, generi e temi attraverso gli attraversamenti del grafo. D'altra parte, questi attraversamenti possono produrre numerose righe intermedie, che devono essere aggregate per calcolare la similarità.
####  Prestazioni delle query
L'Explain di MongoDB riporta un tempo di esecuzione di 1097 ms, con 386.544 documenti esaminati, zero chiavi di indice e un piano `COLLSCAN`. Anche la fase `$lookup` esamina 386.544 documenti e non utilizza indici. In Neo4j, l'introduzione dell'indice `game_title_idx` ha sostituito il `NodeByLabelScan` con un `NodeIndexSeek` per individuare il gioco di riferimento. I DB Hits complessivi sono diminuiti da 1.023.037 a 249.950, con una riduzione di circa il 75,6%, mentre la memoria allocata è rimasta invariata a circa 33,87 MB. Questi dati mostrano un miglioramento significativo del piano Neo4j dopo l'indicizzazione. I tempi e le metriche interne dei due sistemi, tuttavia, non sono direttamente confrontabili.
#### Un'idea diffusa smentita o ridimensionata dai nostri dati
I risultati ridimensionano l'idea che l'utilizzo di un database a grafo garantisca automaticamente prestazioni migliori. Neo4j ha beneficiato dell'indice sul titolo del gioco di riferimento, ma ha comunque dovuto elaborare numerose relazioni e aggregazioni. MongoDB, pur offrendo una struttura documentale adatta a rappresentare generi e temi come array, ha mostrato un costo elevato nel confronto tramite `$lookup` sull'intera collezione. Le prestazioni dipendono quindi dalla struttura dei dati, dagli indici e dal tipo di accesso richiesto.

## 7. Riflessione critica e uso dell'AI (max 250 parole)

Parti in cui è stata usata l'AI, l'Ai è stata utilizzata come suppporto nell'esportazione da MongoDB e imoprtazione su Neo4j. Le query di creazione dei nodi con le ripsettive Labele e i constrints sono però state decise e abbozzate dal team.

Un suggerimento rifiutato e perché:
è stata rifiutata l'idea di inserire le regioni delle speedrun come dei nodi con label a parte perché non cecessarie ai finii del porgetto. 
è stat aanche rifiutat l'idea di inseirre le recensioni, sia come nodi che come proprieà, i file di testo occuperebero troppo spazio e anche qui non sono importanti ai fini di questa parte di porgetto.

Cosa cambieremmo nel modello MongoDB dell'homework 1:
