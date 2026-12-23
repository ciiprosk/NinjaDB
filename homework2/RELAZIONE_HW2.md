# Relazione HW2 – [NinjaDB]
Componenti: [Rosa Passaro, IE22700227, Omar Silano IE22700120, Antonio Vitale IE22700259]

## 1. Workload esteso

| ID  | Operazione                                                                                                                                                                                                                                                                                                                                                                                   | Tipo (R/W) | Frequenza stimata | Campi di filtro/ordinamento                                                                                                                                                                                          | Motivazione della stima (1 riga)                                                                                                                              |
| --- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------- | ----------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| OP1 | Recupera le 10 speedrun più veloci completate ad any% per un gioco e una categoria.                                                                                                                                                                                                                                                                                                          | R          | A                 | `Game.igdb_id`, `Category.name` (categoria Any%), `Speedrun.primary_time_s` (ordinamento crescente).                                                                                                                 | È una funzionalità centrale della pagina di un gioco, consultata frequentemente dagli utenti per visualizzare le migliori prestazioni.                        |
| OP2 | Calcola numero di run, tempo migliore e tempo medio per gioco e categoria, confrontandoli con le metriche del gioco.                                                                                                                                                                                                                                                                         | R          | B                 | `Speedrun.igdb_id`, `Speedrun.category_id` (raggruppamento); `Speedrun.primary_time_s` (filtro e aggregazioni); `n_runs` (ordinamento decrescente).                                                                  | È un'analisi aggregata che richiede l'elaborazione delle run e l'integrazione con le metriche del catalogo, presumibilmente eseguita occasionalmente.         |
| OP3 | Dato un giocatore, trovare altri giocatori che competono negli stessi giochi e nelle stesse categorie, confrontando i rispettivi tempi e individuando i rivali più competitvi.                                                                                                                                                                                                               | R          | M                 | `Speedrunner.player_id` (giocatore di riferimento); `Speedrun.primary_time_s` (filtro e confronto); `Game.igdb_id` e `Category.category_id` (raggruppamento); `x_runs` e `time_difference` (ordinamento).            | È una funzionalità esplorativa che permette ai giocatori di confrontare le proprie prestazioni con quelle degli altri utenti e individuare potenziali rivali. |
| OP4 | Dato un gioco di riferimento, individuare i 20 giochi più simili sulla base delle caratteristiche condivise. Per ciascun gioco, calcolare un punteggio di similarità e ricercare il percorso più breve che lo collega al gioco di riferimento. Infine, confrontare i giochi attraverso le metriche di qualità, popolarità e durata di gioco (Metacritic, OpenCritic, Steam e HowLongToBeat). | R          | B                 | `Game.title`; relazioni `HAS_GENRE`, `HAS_THEME`, `DEVELOPED_BY`, `BELONGS_TO_FRANCHISE`; `similarita` (ordinamento decrescente); `distanza` (ordinamento crescente); metriche Metacritic, OpenCritic, Steam e HLTB. | È un'operazione esplorativa che individua giochi con caratteristiche condivise e ne confronta le metriche, presumibilmente eseguita occasionalmente.          |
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
	 **Rischio al crescere dei dati:** Un aumento delle run comporta una crescita del numero di nodi e relazioni da attraversare. Inoltre, giochi e giocatori molto attivi possono essere collegati a numerose speedrun, aumentando il costo degli attraversamenti durante le interrogazioni.
	 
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
	**Operazioni che motivano la scelta:** OP1, che recupera la piattaforma associata a ciascuna speedrun.
	**Rischio al crescere dei dati:** Le piattaforme più diffuse possono diventare nodi con molte relazioni verso giochi e speedrun.
	
**6. NODO DEVELOPER**
	**Scelta:** Nodo con label `Developer`, identificato univocamente tramite `company_id`. Il nome dell'azienda è memorizzato come proprietà. I giochi sono collegati agli sviluppatori tramite `DEVELOPED_BY`.
	**Alternativa scartata:** Conservare gli sviluppatori come array di stringhe nei giochi, soluzione che può generare ambiguità in presenza di aziende con nomi uguali e rende meno immediati i confronti tra giochi dello stesso sviluppatore.
	**Operazioni che motivano la scelta:** OP4, che individua giochi simili anche attraverso la condivisione degli sviluppatori.
	**Rischio al crescere dei dati:** Gli sviluppatori molto prolifici possono essere collegati a numerosi giochi, aumentando il numero di relazioni da attraversare.
	
**7. NODO FRANCHISE**
	**Scelta:** Nodo con label `Franchise`, identificato tramite il nome. Rappresenta una saga o un universo videoludico condiviso da più giochi. Il collegamento con Game è realizzato tramite `BELONGS_TO_FRANCHISE`.
	**Alternativa scartata:** Mantenere i franchise come array di stringhe nel documento Game, rendendo meno immediato individuare e confrontare tutti i giochi appartenenti alla stessa saga.
	**Operazioni che motivano la scelta:** OP4, che individua giochi simili anche attraverso la condivisione del franchise.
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
Path dell'immagine su GitHub: `homework2/Pasted image 20261216213743.png`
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
Oltre ai vincoli di unicità, Neo4j dispone di 11 indici RANGE: 10 associati ai vincoli UNIQUE e uno aggiuntivo sulla proprietà `Game.title`. Sono inoltre presenti due indici LOOKUP, uno per i nodi e uno per le relazioni, utilizzati per velocizzare la ricerca in base alle label e ai tipi di relazione.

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

| Indice                                                         | OP che lo usano | Neo4j Operatore prima → dopo                                                                                                              | db hits prima → dopo  | ms prima → dopo<br>(operatore di ricerca) | File PROFILE                                        |
| -------------------------------------------------------------- | --------------- | ----------------------------------------------------------------------------------------------------------------------------------------- | --------------------- | ----------------------------------------- | --------------------------------------------------- |
| `category_name_idx` su `Category(name)` *(testato e scartato)* | OP1             | `NodeUniqueIndexSeek` su `Game(igdb_id)` + `Filter` su `Category(name)` → invariato (`NodeUniqueIndexSeek` su `Game(igdb_id)` + `Filter`) | `8056` → `8056`       | `9,36 ms` → `9,36 ms`                     | `profile/op1_before.txt`, `profile/op1_after.txt`   |
| `speedrunner_player_id_unique` su `Speedrunner(player_id)`     | OP3             | `NodeByLabelScan` + `Filter` → `NodeUniqueIndexSeek`                                                                                      | 1.983.701 → 1.232.108 | 282,355 → 145,600                         | `profile/op3_before.txt`, `profile/op3_after.txt`   |
| `speedrunner_player_id_unique` su `Speedrunner(player_id)`     | OP3b            | 2 × `NodeByLabelScan` + `Filter` → `MultiNodeIndexSeek`                                                                                   | 1.543.985 → 40.827    | 337,725 / 202,517 → 45,822                | `profile/op3b_before.txt`, `profile/op3b_after.txt` |
| `game_title_idx` su `Game(title)`                              | OP4             | `NodeByLabelScan` → `NodeIndexSeek`                                                                                                       | 1.025.227 → 252.140   | 494,194 → 2,969                         | `profile/op4_before_completa.txt`, `profile/op4_after_completa.txt` |


Per OP1 è stato testato un indice su `Category(name)` motivato dal filtro `c.name = "Any%"`. Confrontando i piani `PROFILE` prima e dopo la creazione dell'indice, il Query Planner continua a selezionare come unico punto di ingresso il vincolo univoco `game_igdb_id_unique`, lasciando invariati sia i 8.056 db hits sia il tempo di esecuzione (9,36 ms). Poiché in Neo4j gli indici accelerano solo la ricerca dei nodi iniziali e non gli attraversamenti locali, l'indice `category_name_idx` è stato rimosso.

Per OP3 è stato utilizzato l'indice univoco `speedrunner_player_id_unique` sulla proprietà `player_id` del nodo `Speedrunner`, che consente di individuare direttamente il giocatore di riferimento. Nel PROFILE senza indice, ottenuto forzando una scansione tramite `USING SCAN`, Neo4j utilizza `NodeByLabelScan` seguito da un filtro, esaminando 375.789 nodi. Dopo l'attivazione dell'indice, il piano utilizza `NodeUniqueIndexSeek`, che individua il giocatore con soli 2 DB Hits. Gli accessi complessivi al database passano da 1.983.701 a 1.232.108. Il tempo dell'operatore di ricerca passa da 282,355 ms a 145,600 ms.

Lo stesso indice viene utilizzato anche in OP3b, dove occorre individuare due nodi `Speedrunner`, corrispondenti al giocatore di riferimento e al rivale. Prima dell'indicizzazione forzata, il piano esegue due `NodeByLabelScan`; successivamente utilizza `MultiNodeIndexSeek`, effettuando entrambe le ricerche tramite gli indici univoci. Gli accessi complessivi al database diminuiscono da 1.543.985 a 40.827. I DB Hits dell'operatore `ShortestPath` rimangono invariati (40.797), mostrando che il vantaggio dell'indice riguarda principalmente il reperimento dei nodi iniziali e finali, non l'attraversamento del grafo.

Per OP4 è stato testato un indice RANGE sulla proprietà `title` del nodo `Game`, utilizzata per individuare il gioco di riferimento. Prima della sua creazione, Neo4j utilizzava `NodeByLabelScan`, seguito da un filtro sul titolo: la scansione esaminava tutti i 386.544 nodi `Game` e registrava 386.545 DB Hits. Dopo la creazione dell'indice `game_title_idx`, il piano utilizza `NodeIndexSeek`, che individua il nodo di riferimento con soli 2 DB Hits.

I DB Hits complessivi sono passati da 1.025.227 a 252.140, con una riduzione di circa il 75,4%. Il tempo dell'operatore iniziale di ricerca è passato da 494,194 ms a 2,969 ms; questi valori si riferiscono al singolo operatore e non al tempo totale della query. La memoria allocata è rimasta invariata a 28.712.984 byte. L'indice è stato mantenuto perché ha ridotto il costo della ricerca del gioco di riferimento e gli accessi complessivi al database.

## 5. Query in Cypher

| OP  | File MongoDB                         | File Cypher                                                            | Più semplice da scrivere e perché (1 riga)                                                                                                                                                                                                                       |
| --- | ------------------------------------ | ---------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| OP1 | `homework1/queries/op1_query.js`     | `homework2/neo4j/queries/op1.cypher`                                   | MongoDB, perché legge con una `findOne` un array `top_runs` già ordinato, mentre Cypher deve attraversare le relazioni e ordinare le run.                                                                                                                        |
| OP2 | `homework1/queries/op3_aggregate.js` | `homework2/neo4j/queries/op2.cypher`                                   | Cypher, perché permette di attraversare direttamente le relazioni e aggregare i dati tramite `WITH`, mentre MongoDB richiede una pipeline con più stage e un `$lookup` per recuperare le informazioni dei giochi.                                                |
| OP3 | `homework2/mongodb/op3.js`           | `homework2/neo4j/queries/op3.cypher` + `homework2/queries/op3b.cypher` | Cypher, perché le relazioni tra giocatori, run, giochi e categorie sono esplicite; MongoDB richiede diversi `$lookup` e raggruppamenti.                                                                                                                          |
| OP4 | `homework2/mongodb/op4.js` | `homework2/neo4j/queries/op4.cypher` | Cypher, perché calcola la similarità attraversando le relazioni e individua il percorso minimo con `shortestPath()`; MongoDB confronta gli array tramite `$lookup` e `$setIntersection`, senza un equivalente diretto per il percorso minimo. |

## 6. Analisi comparativa

### Somiglianze

In entrambi i database le query partono da dati di riferimento, applicano filtri e collegano informazioni correlate per ottenere i risultati richiesti. MongoDB utilizza operatori come `$match` e `$lookup`, oppure lavora direttamente sugli array incorporati; Neo4j utilizza `MATCH` per attraversare le relazioni tra nodi. Entrambi gli approcci combinano e aggregano i dati quando necessario, applicando successivamente ordinamenti e limitazioni per selezionare i risultati più rilevanti.

### Differenze

In OP1 MongoDB legge una classifica già presente in `leaderboards`, mentre Neo4j la ricostruisce attraversando le relazioni. In OP2 MongoDB usa una pipeline con `$match`, `$group` e `$lookup`; Cypher esprime il raggruppamento con `MATCH` e `WITH`. Le metriche restituite non sono perfettamente coincidenti: la versione MongoDB espone HLTB, Metacritic e OpenCritic, mentre Cypher include anche metriche Steam. In OP3 MongoDB richiede più raggruppamenti e `$lookup` sulla collezione `speedruns`; Neo4j segue le relazioni tra giocatori, run, giochi e categorie. In OP4 MongoDB confronta gli array incorporati di generi, temi, sviluppatori e franchise tramite `$lookup` e `$setIntersection`; Neo4j attraversa le corrispondenti relazioni e applica `shortestPath()` per individuare il percorso minimo tra il gioco di riferimento e ciascun candidato. L'interrogazione aggiuntiva OP3b utilizza `shortestPath` per individuare il percorso minimo tra due speedrunner ed è specifica di Neo4j.

### Esempi

Per OP1, su _Marvel's Spider-Man_ in categoria Any%, entrambe le soluzioni restituiscono la stessa top 10 e il miglior tempo di 10.645 secondi; MongoDB mostra anche il totale di 137 run. OP2 calcola conteggio, tempo minimo e medio per ogni coppia gioco-categoria, selezionando le dieci con più run. In OP3, dato `xko2g798`, vengono selezionate le venti coppie in cui ha svolto più run e, per ciascuna, il rivale con la minore differenza assoluta tra i migliori tempi. Per OP4, usando _Baldur's Gate II: Shadows of Amn_ come riferimento, il punteggio considera quattro caratteristiche condivise. I primi risultati MongoDB sono _Throne of Bhaal_ (9), _Icewind Dale_ (8) e _Baldur's Gate_ (7).

### Vantaggi e limiti

MongoDB è diretto quando i dati sono già incorporati o pre-aggregati, come la leaderboard di OP1, e permette di confrontare gli array in OP4; tuttavia, gli aggregati devono essere mantenuti aggiornati e i `$lookup` estesi possono essere costosi. Neo4j rende esplicite le associazioni e semplifica gli attraversamenti richiesti da OP3 e OP4, includendo la ricerca del percorso minimo; d'altra parte, questi attraversamenti possono generare molte righe intermedie da aggregare.

### Prestazioni delle query

In OP1 l'indice MongoDB riduce i documenti esaminati da 34.051 a uno e il tempo da 116 a 3 ms; in Neo4j l'indice univoco su `Game.igdb_id` riduce i DB Hits da 780.284 a 7.197. In OP2 Neo4j elabora 3.711.181 run, producendo 107.928 gruppi e 33.508.678 DB Hits: l'aggregazione globale richiede comunque la lettura delle run. In OP3 MongoDB esamina circa 3,7 milioni di documenti nella fase iniziale e impiega 9.042 ms; Neo4j registra 1.232.108 DB Hits con l'indice su `Speedrunner.player_id`. In OP4, in Neo4j l'indice su `Game.title` riduce i DB Hits complessivi da 1.025.227 a 252.140 (−75,4%); il tempo dell'operatore di ricerca passa da 494,194 a 2,969 ms. DB Hits e documenti esaminati sono metriche diverse e non direttamente confrontabili.

### Un'idea diffusa smentita o ridimensionata dai nostri dati

I risultati ridimensionano l'idea che un database a grafo sia sempre più efficiente, o più semplice. MongoDB è avvantaggiato quando può leggere dati pre-aggregati o operare su array incorporati; Neo4j è più espressivo negli attraversamenti tra entità collegate. Le prestazioni dipendono dall'operazione, dalla modellazione, dagli indici e dal costo degli attraversamenti, non soltanto dal tipo di database.

## 7. Riflessione critica e uso dell'AI (max 250 parole)

**Parti in cui è stata usata l'AI:**

L'AI è stata utilizzata come supporto durante l'esportazione dei dati da MongoDB e la successiva importazione in Neo4j. Le query per la creazione dei nodi, con le rispettive label e i vincoli, sono state invece decise e inizialmente elaborate dal team.

**Un suggerimento rifiutato e perché:**

È stata rifiutata l'idea di rappresentare le regioni delle speedrun come nodi autonomi, dotati di una label dedicata, poiché non erano necessarie ai fini del progetto.
È stata inoltre rifiutata l'idea di inserire le recensioni, sia come nodi sia come proprietà, poiché i relativi testi avrebbero occupato troppo spazio e non erano rilevanti ai fini del progetto.

**Cosa cambieremmo nel modello MongoDB dell'homework 1:**

Valuteremmo una maggiore attenzione alla gestione delle aggregazioni precalcolate, come le leaderboard. Pur rendendo molto efficienti le operazioni di lettura, queste richiedono un aggiornamento coerente quando vengono inserite o modificate le speedrun. Inoltre, introdurremmo eventuali indici aggiuntivi sulla base delle operazioni più frequenti, verificandone l'effettivo beneficio tramite `explain()`.
