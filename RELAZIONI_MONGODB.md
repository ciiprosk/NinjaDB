# Relazioni tra i documenti MongoDB

Questo documento descrive come collegare le collezioni del progetto di analisi
dei videogiochi, quale chiave usare e perché scegliere embedding, referencing o
un modello ibrido. In MongoDB questi collegamenti sono logici: il database non
impone automaticamente una foreign key. La loro correttezza va verificata
durante l'import e mantenuta dagli script applicativi.

## Percorso di integrazione dei dataset

I file raccolti sono fonti diverse, non database che devono essere fusi in un
unico documento o in un'unica collezione. Il modello consigliato usa `games`
come catalogo centrale e collega le altre collezioni con chiavi stabili. In
questo modo, unire una fonte al catalogo non cambia la chiave da usare per
collegare la fonte successiva.

```text
                         igdb_clean
                              ^
                              | games.igdb_id = igdb_clean.id
                              |
reviews -- game.join_key --> games <-- game_join_key -- speedruns
                              ^                           |
                              |                           | aggregazione per
                              +------ leaderboards <------+ gioco/categoria
                                   game_join_key
```

Il diagramma rappresenta collegamenti logici, non un'unica collezione
denormalizzata. La sequenza pratica è:

| Passo | Dataset / collezione da collegare | Chiave e risultato | Stato |
|---|---|---|---|
| 1 | `games.json` → `games` | Usare `join_key` come chiave interna canonica; nel dataset attuale coincide con `_id`. I dati Steam, Metacritic, OpenCritic e HLTB già presenti nella scheda rimangono campi di `games`. | Base del modello. Verificare che la collezione sia stata importata in MongoDB. |
| 2 | `igdb_clean.json` → `igdb_clean` | Collegare `games.igdb_id` a `igdb_clean.id`. Ogni scheda `games` ha zero o un record IGDB corrispondente; un record IGDB può essere associato a più schede `games`. | Chiave identificata; conservare record senza match e non fondere schede solo perché condividono l'ID IGDB. |
| 3 | `reviews.jsonl` → `reviews` | Collegare `reviews.game.join_key` a `games._id`/`games.join_key`. Ne risulta una relazione gioco 1:N recensioni. | Chiave già presente nei documenti delle recensioni; l'import di `reviews` è stato confermato. Controllare i riferimenti senza corrispondenza dopo aver verificato `games`. |
| 4 | `speedruns_clean.json` → `speedruns` | `speedruns.game_id` non è una chiave di `games`. Prima creare una mappa verificata Speedrun.com `game_id` → `games.join_key`; poi aggiungere `game_join_key` alle run mappate. Ne risulta gioco 1:N run. | Da realizzare. I casi ambigui o mancanti restano irrisolti e vanno conteggiati. |
| 5 | `speedruns` → `leaderboards` | Dopo il mapping, raggruppare le run per `game_join_key` e `category_id`, ordinare per tempo e conservare al massimo dieci run per gruppo. | Collezione derivata proposta, non parte dei file sorgente. |
| 6 | Campi array in `games` e `igdb_clean` | `developers`, `genres`, `platforms`, `collections` e `similar_games` descrivono relazioni N:M o associazioni multiple; oggi sono array di valori o ID, non collezioni autonome di entità. | Già rappresentati come attributi dei documenti; chiarire nel modello se restano embedded o diventano riferimenti. |

### Perché il catalogo `games` è il punto di raccordo

`games.join_key` è la chiave interna comune che consente di collegare le
recensioni e, dopo aver creato la mappa, le speedrun. `games.igdb_id` svolge
invece il ruolo di chiave esterna verso il catalogo IGDB. Sono identificativi
diversi e non vanno sostituiti l'uno con l'altro.

Il flusso di arricchimento è quindi: partire dalle schede `games`, aggiungere
solo i campi IGDB utili tramite `igdb_id`, poi collegare recensioni e run con
`join_key`/`game_join_key`. Le recensioni e le run restano documenti separati,
perché sono collezioni numerose e potenzialmente crescenti. Si può usare
`$lookup` quando una query deve leggere insieme i documenti; non è necessario
incorporare permanentemente tutti i record nel gioco.

Non consolidare automaticamente in una sola scheda `games` record con lo
stesso `igdb_id`: nel dataset possono rappresentare release o varianti
distinte. Analogamente, un titolo simile non basta per collegare una run a un
gioco. La chiave canonica e le mappe verificate devono essere preservate
durante ogni fase d'importazione.

`games` contiene già metriche raccolte da più fonti, ma questo non significa
che i file originali siano tutti collezioni distinte in MongoDB. In particolare,
le recensioni sono documenti nella collezione `reviews`; i dati descrittivi e
le metriche aggregate restano nel documento `games`. Verificare separatamente
quali collezioni, oltre a `reviews`, siano effettivamente state importate.

MongoDB e Neo4j, se entrambi richiesti dal progetto complessivo, restano
database distinti. La stessa identità di gioco (`games.join_key`) può essere
usata come chiave del nodo `Game` in Neo4j; le relazioni e i nodi del grafo
vanno creati tramite ETL usando solo mapping verificati. Non esiste un join
automatico tra i due database.

## Collezioni e chiavi principali

| Collezione | Identificatore | Ruolo |
|---|---|---|
| `games` | `_id`, che nel dataset coincide con `join_key` | Catalogo principale e unità di analisi scelta dal gruppo |
| `reviews` | `_id` della recensione | Una recensione per documento |
| `igdb_clean` | `id` IGDB | Catalogo IGDB di riferimento |
| `speedruns` | `_id` della run Speedrun.com | Una run per documento |
| `leaderboards` | chiave applicativa composta da gioco e categoria | Vista derivata delle prime dieci run per gioco/categoria |

`games.join_key` è un identificatore interno di gioco e nel dataset attuale
coincide con `games._id`. `igdb_clean.id` è invece un intero assegnato da IGDB.
Gli ID di Speedrun.com, come `game_id`, `category_id` e `player_id`, appartengono
alla loro sorgente e non sono intercambiabili con le chiavi del catalogo.

## 1. Recensioni e giochi

**Cardinalità:** un gioco può avere zero o molte recensioni; ogni recensione è
associata a zero o un gioco identificato nel catalogo.

**Collegamento:** `reviews.game.join_key` → `games._id` (equivalente a
`games.join_key` nel dataset attuale).

**Modello scelto: ibrido.** La recensione resta un documento autonomo nella
collezione `reviews`, perché il numero di recensioni per gioco è elevato e il
testo può essere lungo. Il sotto-documento `game` conserva la chiave e alcuni
attributi del gioco utili a filtrare o analizzare le recensioni senza dover
eseguire sempre un `$lookup`.

**Alternativa scartata:** incorporare tutte le recensioni in un array dentro
`games`. Sarebbe inadatto perché l'array crescerebbe senza limite, renderebbe
costosi gli aggiornamenti e potrebbe superare il limite BSON di 16 MB per
documento. Mantenere i documenti separati è coerente con OP2 e con le analisi
per fonte e score.

Esempi schematici:

```json
{
  "_id": "examplegame",
  "join_key": "examplegame",
  "title": "Example Game"
}
```

```json
{
  "_id": "review-id",
  "game": {
    "join_key": "examplegame",
    "genres": ["Adventure"]
  },
  "source": "opencritic",
  "source_type": "critic"
}
```

Per ottenere i campi aggiornati del gioco:

```javascript
db.reviews.aggregate([
  {
    $lookup: {
      from: "games",
      localField: "game.join_key",
      foreignField: "_id",
      as: "game_details"
    }
  }
])
```

Se si modifica il titolo o un altro dato copiato in `reviews.game`, il gruppo
deve decidere se mantenerlo come snapshot storico oppure aggiornarlo tramite
script. Gli attributi copiati non devono essere trattati come fonte canonica:
il catalogo `games` resta il riferimento. L'eventuale indice su
`reviews.game.join_key` va valutato in base ai filtri e ai `$lookup` effettivi;
`games._id` è già indicizzato automaticamente.

## 2. Catalogo principale e IGDB

**Cardinalità:** una scheda in `games` può riferirsi a zero o un record IGDB;
più schede `games` possono riferirsi allo stesso record IGDB.

**Collegamento:** `games.igdb_id` → `igdb_clean.id`.

**Modello scelto: referencing con arricchimento selettivo.** `games` conserva
l'ID IGDB e i campi IGDB utili alle operazioni; `igdb_clean` può restare
separata per audit o query specifiche. L'importazione dei campi IGDB in
`games` è una forma di denormalizzazione da motivare con il workload.

**Alternativa scartata:** collegare i cataloghi tramite `join_key`. Il valore
normalizzato non è univoco in `igdb_clean` e l'uguaglianza dei titoli non
dimostra che due record rappresentino la stessa release. Anche `games.igdb_id`
può ripetersi: non va dichiarato univoco senza prima cambiare e verificare il
modello.

Esempi schematici:

```json
{
  "_id": "examplegame",
  "join_key": "examplegame",
  "title": "Example Game",
  "igdb_id": 12345
}
```

```json
{
  "_id": 12345,
  "id": 12345,
  "name": "Example Game",
  "genres": ["Adventure"]
}
```

Il join si può eseguire così:

```javascript
db.games.aggregate([
  {
    $lookup: {
      from: "igdb_clean",
      localField: "igdb_id",
      foreignField: "id",
      as: "igdb_details"
    }
  }
])
```

Un indice univoco su `igdb_clean.id` è appropriato solo dopo aver verificato
l'unicità nei dati importati; `games.igdb_id` deve invece ammettere valori
ripetuti. I record senza corrispondenza vanno conteggiati e conservati per
l'analisi dei dati mancanti, non collegati automaticamente per titolo.

## 3. Speedrun e giochi

**Cardinalità prevista:** un gioco può avere zero o molte run; ogni run mappata
è associata a un gioco del catalogo.

**Stato attuale:** `speedruns.game_id` contiene l'identificativo del gioco su
Speedrun.com. Non esiste un collegamento diretto verificato verso `games`,
`igdb_clean` o Steam.

**Collegamento da creare:** aggiungere `game_join_key` a una run soltanto dopo
aver costruito e controllato la mappa
`Speedrun.com game_id` → `games.join_key`. Conservare sempre `game_id`
originale. I match ambigui e mancanti devono restare espliciti e non ricevere
una chiave scelta dal solo confronto dei titoli.

**Modello scelto: referencing.** Ogni run resta un documento autonomo in
`speedruns`; milioni di run non vanno incorporate nel documento del gioco.
Questo supporta OP1 e OP3 e permette di mantenere lo storico completo.

**Alternativa scartata:** inserire tutte le run in `games`. L'array sarebbe
illimitato e crescerebbe continuamente; aumenterebbe anche il costo degli
aggiornamenti e il rischio di superare 16 MB.

Esempio dopo il mapping verificato:

```json
{
  "_id": "speedrun-com-run-id",
  "game_id": "speedrun-com-game-id",
  "game_join_key": "examplegame",
  "category_id": "category-id",
  "player_id": "player-id",
  "primary_time_s": 1234.5
}
```

`category_id` e `player_id` sono ID Speedrun.com, non riferimenti a collezioni
del progetto finché non vengono importati i relativi cataloghi. L'affermazione
del gruppo che tutte le run raccolte sono verificate deriva dal processo di
raccolta: il documento sorgente non contiene un campo di verifica da usare come
filtro.

Per OP1, dopo il mapping, è candidato un indice composto su
`{ game_join_key: 1, category_id: 1, primary_time_s: 1 }`: prima uguaglianza
sul gioco e sulla categoria, poi ordinamento crescente sul tempo. La scelta va
confermata con `explain("executionStats")`.

## 4. Speedrun e leaderboard

**Cardinalità:** ogni documento `leaderboards` corrisponde a una coppia
gioco/categoria; contiene al massimo dieci run selezionate dalla collezione
`speedruns`. Una run può comparire nella classifica della propria coppia.

**Collegamento:** `leaderboards.game_join_key` → `games._id`; le run incluse
sono identificate dal loro `_id` di Speedrun.com.

**Modello scelto: ibrido e derivato.** `speedruns` conserva lo storico
completo. `leaderboards` duplica solo le prime dieci run per rendere rapida la
lettura della classifica richiesta da OP1. L'array `top_runs` ha dimensione
limitata, a differenza di un array con tutte le run.

Esempio schematico:

```json
{
  "_id": "examplegame:category-id",
  "game_join_key": "examplegame",
  "category_id": "category-id",
  "top_runs": [
    {
      "run_id": "speedrun-com-run-id",
      "player_id": "player-id",
      "primary_time_s": 1234.5
    }
  ]
}
```

Creare un indice univoco sulla coppia `{ game_join_key, category_id }` dopo
aver controllato eventuali duplicati. Quando viene aggiunta o corretta una run,
l'operazione deve aggiornare `speedruns` e ricalcolare la top 10 della coppia
corrispondente. Se l'aggiornamento delle due collezioni non è atomico, la
procedura deve poter essere rieseguita senza duplicare la run o la classifica.
L'array annidato `top_runs` offre anche il pattern per un aggiornamento con
`$push`/`$slice` o per il ricalcolo controllato della classifica.

**Alternativa scartata:** calcolare la top 10 leggendo e ordinando tutte le run
a ogni richiesta. È possibile e va misurato come baseline; la collezione
derivata si giustifica solo se l'accesso alla leaderboard è frequente e il
risultato delle misure lo supporta.

## 5. Array di attributi e relazioni N:M

`games` contiene campi come `genres`, `platforms`, `developers`, `publishers`
e `collections` sotto forma di array di stringhe. In questo modello sono
etichette incorporate nel documento di gioco, non riferimenti a documenti
separati: per esempio, il nome dello sviluppatore è ripetuto nei giochi a cui
è associato.

È una scelta semplice per OP5, che aggrega i giochi per sviluppatore o
collezione. L'alternativa è creare collezioni `developers`, `genres` o
`collections` e riferimenti con ID stabili, utile se tali entità hanno propri
attributi o devono essere aggiornate e interrogate indipendentemente. Se si
mantengono stringhe, normalizzare con cautela spazi, maiuscole e varianti dei
nomi e documentare che non sono identificatori canonici. La crescita di questi
array va controllata: sono liste di attributi del singolo gioco, non liste
illimitate di eventi o recensioni.

Anche `igdb_clean.similar_games` è un array di ID IGDB, quindi rappresenta
collegamenti N:M tra giochi. Prima di usarli, verificare che ogni ID esista in
`igdb_clean.id`; non convertirli in chiavi `games.join_key` senza una mappa
verificata.

## Controlli di integrità consigliati

1. Verificare che ogni `reviews.game.join_key` trovi un `games._id`; contare e
   riportare i riferimenti senza corrispondenza.
2. Verificare che ogni `games.igdb_id` valorizzato trovi un
   `igdb_clean.id`; mantenere distinti i record non mappati.
3. Per le speedrun, riportare quanti `game_id` sono mappati in modo esatto,
   quanti sono ambigui e quanti non hanno match. Non scartare gli ID sorgente.
4. Verificare che ogni `leaderboards.game_join_key` esista in `games` e che la
   coppia gioco/categoria sia unica.
5. Applicare i controlli negli script di preprocessing/import e salvare i
   conteggi risultanti. Gli indici aiutano le query e possono imporre alcune
   unicità, ma non sostituiscono la verifica delle relazioni e della qualità
   dei match.

Per gli schemi correnti e i conteggi dei dataset consultare
[`SCHEMI_DATI_ATTUALI.md`](./SCHEMI_DATI_ATTUALI.md); per il workload e le
operazioni consultare [`OPERAZIONI_MONGODB.md`](./OPERAZIONI_MONGODB.md).



## SE VOGLIAMO MOLTE A MOLTI 
nei dati **possibili relazioni molti-a-molti (N:M)**, anche se al momento alcune sono rappresentate come array di valori dentro `games`, non come documenti collegati tra collezioni.

| Relazione | Perché è N:M | Rappresentazione attuale |
|---|---|---|
| Gioco ↔ Sviluppatore | Un gioco può avere più sviluppatori e uno sviluppatore può lavorare su più giochi | `games.developers[]` contiene nomi |
| Gioco ↔ Genere | Un gioco può avere più generi e un genere può appartenere a molti giochi | `games.genres[]` |
| Gioco ↔ Piattaforma | Un gioco può uscire su più piattaforme e ogni piattaforma ospita molti giochi | `games.platforms[]` |
| Gioco ↔ Collezione/franchise | Un gioco può appartenere a una collezione e una collezione può comprendere più giochi | `games.collections[]` |
| Gioco ↔ Gioco simile | Un gioco può indicarne molti e lo stesso gioco può essere indicato da molti altri | `igdb_clean.similar_games[]`, con ID IGDB |

Per esempio, `games.developers[]` esprime già logicamente una relazione N:M. Però, dato che contiene nomi e non ID di documenti `developers`, **non è ancora un collegamento tra due collezioni**.

Per il workload attuale, terrei generi, piattaforme e sviluppatori incorporati come array in `games`: sono comodi per le aggregazioni e non sembrano liste di eventi illimitate. Se invece volete dimostrare esplicitamente una relazione N:M tra collezioni, potreste modellare `developers` come collezione separata e collegarla ai giochi con ID; non lo farei senza una necessità, perché complica import e query.

In `RELAZIONE.md` ci sono tre bozze. **Le cardinalità e alcune idee sono corrette, ma non tutte le scelte descritte sono adatte al modello attuale:**

1. **Gioco–Speedrun:** la cardinalità **1:N** è giusta. Anche conservare solo una top 10 incorporata e tenere tutte le run separate è una buona idea. Però il collegamento effettivo run→gioco non è ancora verificato e la top 10 in `leaderboards` è ancora una proposta, non una struttura già realizzata.
2. **Giocatore–Speedrun:** **1:N** e referencing sono ragionevoli se ogni run ha un solo `player_id`. L’ID del giocatore è presente nelle run, ma non avete una collezione separata dei giocatori: quindi il riferimento è al momento solo logico.
3. **Gioco–Recensioni:** la cardinalità **1:N** è corretta, ma incorporare tutte le recensioni nel documento `games` **non è una buona scelta**: le recensioni sono numerose e i testi possono far crescere troppo il documento. È più adatto tenere le recensioni separate e incorporare, al massimo, un riepilogo o un sottoinsieme limitato.

Inoltre, OP6 nella bozza riguarda i personaggi e il workload è superato. Quindi: **non eliminerei le relazioni, ma correggerei la modellazione e aggiornerei le operazioni** usando `RELAZIONI_MONGODB.md` come riferimento.

In breve: **IGDB è una fonte di dati; `games` è il catalogo integrato che usate per le analisi**.

- **`igdb_clean`** contiene i record ripuliti provenienti da IGDB: nome, data di uscita, generi, piattaforme, sviluppatori, franchise e giochi simili. Il suo identificativo stabile è `id`.
- **`games`** raccoglie le schede del vostro progetto: ha la chiave interna `join_key` e, quando disponibile, `igdb_id`. Integra anche informazioni e metriche di altre fonti, come Metacritic, OpenCritic, Steam e HowLongToBeat.

Le due collezioni si collegano così: `games.igdb_id` → `igdb_clean.id`. Non è un rapporto uno-a-uno: più schede `games` possono puntare allo stesso ID IGDB, e alcune schede `games` non hanno un ID IGDB. Per questo `games` non è semplicemente una copia di IGDB: è la vostra scheda di analisi arricchita. La differenza e gli schemi sono descritti in `SCHEMI_DATI_ATTUALI.md`.

Una cosa da decidere per la relazione è cosa rappresenta esattamente una scheda `games`: un gioco, una release o un prodotto/versione. Non bisogna accorpare automaticamente schede solo perché hanno lo stesso `igdb_id`.