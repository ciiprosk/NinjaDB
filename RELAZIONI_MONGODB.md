# Relazioni tra i documenti MongoDB

Questo documento descrive come sono rappresentate le relazioni del progetto di
analisi dei videogiochi e come le scelte supportano il workload. Il catalogo
per scheda `merged_games` combina `games` e i campi IGDB utili da `giochi`;
`gioco_merged` consolida invece le schede per ID IGDB e conserva le chiavi
sorgente in `games_source_join_keys`. Il corpus completo resta in `recensioni`,
mentre un campione limitato viene incorporato in `gioco_merged`; le speedrun
restano separate per la loro mole. `leaderboards` è una vista derivata ibrida
prevista. In MongoDB
i riferimenti sono logici: il database non impone automaticamente una foreign
key. La loro correttezza va verificata durante l'import e mantenuta dagli
script applicativi.

## Stato iniziale: collezioni sorgente

All'inizio il database del progetto è organizzato in quattro collezioni
sorgente. Le prime due sono cataloghi da integrare; recensioni e speedrun
rimangono collezioni autonome per la quantità e la crescita dei documenti.

| Collezione | Documenti osservati | Contenuto |
|---|---:|---|
| `giochi` | 386.555 | Catalogo IGDB; identificativo `id` |
| `games` | 770.874 | Catalogo del progetto; `_id` coincide con `join_key` |
| `recensioni` | 6.473.492 | 5.702.092 recensioni e 771.400 documenti di metadati delle pubblicazioni |
| `speedrun` | 5.001.253 | Una run Speedrun.com per documento |

`giochi` è il nome fisico attuale del catalogo che nei documenti precedenti
era chiamato `igdb_clean`; il file sorgente mantiene il nome `igdb_clean.json`.

## Merge e embedding di IGDB nel catalogo giochi

Il merge collega `games.igdb_id` a `giochi.id` e materializza il risultato in
`merged_games`. Questo è il documento combinato: mantiene i dati originali del
gioco nel sotto-documento `game` e i campi IGDB aggiuntivi in
`igdb_additional`, insieme agli indicatori `igdb_matched` e `source`.
La collezione separata `gioco_merged` ricostruisce una scheda per ID IGDB,
unificando i dati delle righe `games` associate e conservando le chiavi sorgente.

```text
games --------------------\
                           +--> merged_games
giochi -- giochi.id = games.igdb_id  (game + igdb_additional,
                                      igdb_matched e source)
```

Nel database controllato `merged_games` contiene 774.729 documenti:
652.262 giochi con match IGDB, 118.612 giochi senza match e 3.855 documenti
IGDB-only. I record senza match restano rappresentati, ma non vanno collegati
per semplice somiglianza del titolo. Le collezioni sorgente `games` e
`giochi` rimangono disponibili; `merged_games` è il catalogo combinato da
usare quando servono i campi di entrambe.

## Recensioni, speedrun e leaderboard

Il corpus completo in `recensioni` e lo storico delle run in `speedrun`
restano collezioni separate. Il campione limitato di recensioni è incorporato
in `gioco_merged.reviews`, raggruppato per ID IGDB. Una recensione si
collega alla scheda sorgente tramite `recensioni.game.join_key`; il merge la
riconduce a `gioco_merged` tramite `games_source_join_keys`. Una run potrà collegarsi tramite
`speedrun.game_join_key` solo dopo una mappatura verificata da Speedrun.com
`game_id` a `games.join_key`.

`leaderboards` è una collezione derivata ibrida prevista, ma non presente nel
database controllato: conterrebbe al massimo le prime dieci run per gioco e
categoria, mentre lo storico completo rimarrebbe in `speedrun`.

### Campione recensioni: stato osservato (3 dicembre 2026)

Lo script `queries/embed_reviews_in_gioco_merged.js` ha incorporato il
campione in 53.033 dei 386.555 documenti di `gioco_merged`. I due array sono
`critic_reviews` e `steam_users`:

| Campione | Giochi con almeno un elemento | Recensioni incorporate |
|---|---:|---:|
| Critica Metacritic/OpenCritic | — | 68.982 |
| Utenti Steam | — | 177.834 |
| Totale | 53.033 | 246.816 |

Il limite è di sei recensioni critiche per ID IGDB, al massimo due per
ciascuna fascia 0–59, 60–79 e 80–100, e sei recensioni Steam, al massimo tre
positive e tre negative. I controlli finali hanno confermato tutti questi
limiti e un massimo complessivo di 12 recensioni per documento. La selezione
è stabile: ordina gli ID delle recensioni e prende i primi risultati in ogni
fascia/polarità.

La verifica di copertura ha trovato 109.430 `join_key` con recensioni
campionabili: 97.775 sono mappate senza ambiguità tramite
`games_source_join_keys`; 11.655 non trovano un documento `gioco_merged` e
restano nella collezione autorevole `recensioni` senza campione embedded.
Queste chiavi corrispondono a 195.539 recensioni candidate non incorporate.
Non sono stati usati match alternativi ambigui basati sul titolo o sulla
chiave IGDB normalizzata.

### Perché `games.join_key` resta il punto di raccordo

`games.join_key` è la chiave interna comune per collegare recensioni e, dopo
aver creato la mappa verificata, speedrun. `games.igdb_id` identifica il
record sorgente IGDB e permette di incorporarne i campi in `merged_games`; non
è la chiave interna e non va sostituito a `join_key`.

Il flusso mantiene `games` e `giochi` come collezioni sorgente. `gioco_merged`
consolida i dati per ID IGDB; i campioni recensione arrivano tramite il match
esatto fra `recensioni.game.join_key` e `games_source_join_keys`. Le recensioni
non mappate restano nel corpus sorgente. Le run restano separate e si
collegano al catalogo con `game_join_key` solo dopo una mappatura verificata.

Non consolidare automaticamente in una sola scheda `games` record con lo
stesso `igdb_id`: nel dataset possono rappresentare release o varianti
distinte. Analogamente, un titolo simile non basta per collegare una run a un
gioco. La chiave canonica e le mappe verificate devono essere preservate
durante ogni fase d'importazione.

`games` e `giochi` conservano i cataloghi di origine; `gioco_merged` è il
catalogo derivato per ID IGDB. Le recensioni e le run restano documenti
separati nelle collezioni `recensioni` e `speedrun`; `gioco_merged` contiene
solo il campione limitato di recensioni.

### Release: chiave stabile e gruppi candidati

Non cambiare `games.join_key`: identifica la singola scheda sorgente e viene
usato come riferimento logico dalle recensioni. Non assegnare numeri in base
all'ordine delle date: nuove date o release con la stessa data renderebbero
instabile la numerazione e non distinguerebbero da sole remake, remaster, port
o edizioni.

Lo script `queries/create_gioco_merged.js` ricostruisce `gioco_merged` da
`giochi` e associa i dati di `games` tramite `games.igdb_id = giochi.id`.
Produce un documento per ogni `giochi.id` univoco e usa l'ID numerico anche
come `_id`. La data di prima uscita resta un attributo IGDB, ma non determina
il raggruppamento: righe `games` con lo stesso `igdb_id` vengono unificate
anche se hanno chiavi o date differenti. ID IGDB distinti restano documenti
distinti anche quando titolo, chiave normalizzata o data coincidono.

La struttura contiene `_id`, `join_key`, `igdb`, `hltb`, `metacritic`, `steam`
e `opencritic`. Nome, data, piattaforme e altri metadati in `igdb` provengono
da `giochi`; i quattro oggetti metriche uniscono i valori non vuoti delle
schede `games` associate, campo per campo. I campi vuoti non sovrascrivono
quelli valorizzati; in caso di conflitto prevale la riga con più campi metrici
valorizzati, con spareggio deterministico per `join_key`. Le metriche non
vengono sommate. `join_key` usa la chiave IGDB quando disponibile;
`games_source_join_keys` conserva tutte le chiavi originali di `games`, così
le recensioni restano collegabili anche se le schede vengono unificate. La
creazione di `gioco_merged` non incorpora il corpus delle recensioni: lo
script ibrido aggiunge separatamente il campo limitato `reviews`. I record `games` senza
`igdb_id` o con un ID senza corrispondenza IGDB non entrano in questa
collezione, perché non hanno l'ID numerico usato come `_id`; i conteggi sono
riportati separatamente. I record IGDB senza corrispondenza in `games` vengono
mantenuti con gli oggetti metriche vuoti.

Il merge interrompe l'esecuzione se trova ID IGDB duplicati o righe `games`
con chiavi mancanti/incoerenti. Crea una staging, verifica il conteggio e gli
indici e, se `gioco_merged` esiste già, la rinomina in una collezione di backup
con timestamp prima di promuovere la staging. Non elimina la vecchia
collezione. Se trova staging lasciate da un'esecuzione precedente, si ferma
per evitare di sovrascriverle. Richiede permessi per creare indici e
rinominare collezioni. Si può incollare direttamente in `mongosh` oppure
eseguire con:

```sh
mongosh --file queries/create_gioco_merged.js
```

Nel database controllato *The Legend of Zelda: Ocarina of Time* ha due
documenti IGDB distinti: `id: 1029` del `1998-11-21` e `id: 405460` del
`2026-11-05`; diventano due documenti perché hanno ID diversi, non per la
data. *Marvel's Spider-Man* (`id: 19565`) ha invece due righe `games` con
chiavi diverse (`marvelsspiderman` e `marvelsspiderman_2018`): il risultato
contiene un solo documento e conserva entrambe in `games_source_join_keys`.
Il collegamento via ID IGDB non garantisce che ogni metrica appartenga alla
specifica release; `games` resta disponibile per analisi a livello di scheda.

MongoDB e Neo4j, se entrambi richiesti dal progetto complessivo, restano
database distinti. La stessa identità di gioco (`games.join_key`) può essere
usata come chiave del nodo `Game` in Neo4j; le relazioni e i nodi del grafo
vanno creati tramite ETL usando solo mapping verificati. Non esiste un join
automatico tra i due database.

## Collezioni e chiavi principali

| Collezione | Identificatore | Ruolo nel modello |
|---|---|---|
| `games` | `_id`, che nel dataset coincide con `join_key` | Collezione sorgente del catalogo di progetto |
| `merged_games` | chiave del documento derivato | Catalogo arricchito per scheda, previsto dal modello ma non presente nel database controllato |
| `gioco_merged` | ID IGDB numerico (`_id`) | Merge per ID IGDB; conserva le chiavi sorgente e contiene `reviews` |
| `reviews` (`recensioni`) | `_id` della recensione | Corpus completo e fonte autorevole; riferimento manuale al gioco |
| `speedruns` (`speedrun`) | `_id` della run Speedrun.com | Una run per documento; riferimento manuale al gioco dopo mapping verificato |
| `leaderboards` | coppia `game_join_key`/`category_id` | Collezione derivata prevista: top 10 limitata per gioco/categoria |
| `giochi` | `id` IGDB | Collezione sorgente del catalogo IGDB |

### Nomi e stato osservati nel database locale `ninjaDB` (3 dicembre 2026)

Il controllo sul MongoDB locale ha rilevato queste collezioni e conteggi. I
nomi in inglese usati nel resto del documento descrivono il modello logico;
la tabella seguente indica i nomi fisici effettivi nel database controllato.
Gli esempi che usano `reviews` e `speedruns` corrispondono rispettivamente
alle collezioni fisiche `recensioni` e `speedrun`.

| Nome fisico | Documenti | Corrispondenza / ruolo osservato |
|---|---:|---|
| `games` | 770.874 | Catalogo applicativo |
| `giochi` | 386.555 | Catalogo IGDB, precedentemente indicato nei documenti come `igdb_clean`; contiene `id`, `name` e metadati IGDB |
| `merged_games` | — | Non presente nel database controllato |
| `gioco_merged` | 386.555 | Una scheda per ID IGDB; 53.033 documenti contengono `reviews` |
| `speedrun` | 5.001.253 | Corrisponde alla collezione logica `speedruns` |
| `recensioni` | 6.473.492 | Include 5.702.092 recensioni e 771.400 documenti di metadati delle pubblicazioni |
| `leaderboards` | — | Non presente nel database al momento del controllo; resta una collezione derivata prevista |

`giochi` è identificabile come il catalogo IGDB anche dal conteggio e dai
campi: è la collezione ora usata al posto del nome `igdb_clean` presente nei
documenti precedenti. Nel database controllato `merged_games` non è presente.
`gioco_merged` contiene una scheda per ID IGDB, conserva le chiavi sorgente in
`games_source_join_keys` e incorpora i campioni collegati tramite tali chiavi.

`games.join_key` è un identificatore interno di gioco e nel dataset attuale
coincide con `games._id`. `games.igdb_id` conserva l'ID della fonte IGDB.
Gli ID di Speedrun.com, come `game_id`, `category_id` e `player_id`, appartengono
alla loro sorgente e non sono intercambiabili con le chiavi del catalogo.

## 1. Recensioni e giochi

**Cardinalità:** un gioco può avere zero o molte recensioni; ogni recensione è
associata a zero o un gioco identificato nel catalogo.

**Collegamento:** `reviews.game.join_key` → `games._id` (equivalente a
`games.join_key` nel dataset attuale).

**Pattern scelto: ibrido.** Tutte le recensioni, una per documento, restano
nella collezione fisica `recensioni` (logica `reviews`): è la fonte completa e
autorevole. Per consultare alcuni esempi insieme alla scheda consolidata, si
incorpora in `gioco_merged.reviews` un campione di massimo 12 recensioni
per ID IGDB. Le recensioni appartenenti a più `games_source_join_keys` dello
stesso ID IGDB competono nello stesso campione. Il campione è una copia
limitata e rigenerabile, non sostituisce il corpus né viene usato come misura
statistica dell'utenza.

**Criterio di selezione:** includere solo recensioni con testo non vuoto.
Selezionare fino a sei recensioni critiche OpenCritic e Metacritic insieme
(`source_type: "critic"`), due per fascia di `score.normalized_100`: bassa
(0–59), media (60–79) e alta (80–100). Aggiungere fino a sei recensioni Steam
di utenti (`source_type: "user"`), tre con `voted_up: false` e tre con
`voted_up: true`. Se una fascia o polarità non ha abbastanza recensioni per un
gioco, incorporare quelle disponibili senza duplicare o allargare il criterio.
La selezione è stabile: all'interno di ogni fascia o polarità si ordinano gli
ID delle recensioni in modo crescente.

La selezione usa il collegamento esatto tra `recensioni.game.join_key` e gli
elementi di `gioco_merged.games_source_join_keys`; chiavi mancanti o non
mappate non vengono assegnate tramite fuzzy matching. È ripetibile e conserva
l'ID originale, il bucket, `source`, `source_type`, `date` e `text`. Per le
recensioni critiche conserva inoltre `score`, utile
per vedere la fascia e il valore originale/normalizzato; per Steam conserva
`voted_up`, che distingue le raccomandazioni positive e negative senza
duplicare il valore in `score.raw`. Autore e pubblicazione non vengono
incorporati nel campione compatto. Il dataset non ha un campo lingua
documentato: questo criterio non garantisce che i testi siano in inglese. I
punteggi Steam non vanno confrontati come valori numerici con quelli
OpenCritic. Per OP2 le metriche aggregate restano la base del confronto; gli
esempi incorporati servono a contestualizzarlo.

**Alternativa scartata:** incorporare tutte le recensioni nel catalogo.
Il numero e la lunghezza dei testi farebbero crescere documenti senza limite,
aumentando costi e rischio di superare il limite BSON di 16 MB. Non si scarta
il referencing per l'archivio completo: si evita soltanto di doverlo interrogare
per mostrare il piccolo campione.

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

Nel documento arricchito, il campione può avere una forma simile a:

```json
{
  "reviews": {
    "critic_reviews": [
      {
        "review_id": "review-id",
        "bucket": "critic_high",
        "source": "metacritic",
        "source_type": "critic",
        "score": { "raw": 85, "normalized_100": 85 },
        "date": "2024-01-15",
        "text": "Testo della recensione"
      }
    ],
    "steam_users": [
      {
        "review_id": "review-id",
        "bucket": "steam_positive",
        "source": "steam",
        "source_type": "user",
        "date": "2024-01-15",
        "voted_up": true,
        "text": "Testo della recensione"
      }
    ]
  }
}
```

Lo script `queries/embed_reviews_in_gioco_merged.js` rigenera
`gioco_merged.reviews` da `recensioni`. Richiede MongoDB 5.0 o
successivo e usa collezioni temporanee. Verifica che ogni chiave sorgente
punti a un solo ID IGDB, segnala i riferimenti senza corrispondenza e
interrompe il processo in caso di ambiguità. Aggiorna solo il campo derivato
`reviews`, senza modificare il corpus; rimuove i campioni precedenti per cui
non è stato prodotto un nuovo campione e migra il vecchio campo
`review_samples`. Le critiche conservano `score`, mentre Steam conserva
`voted_up`; autore e pubblicazione restano nel corpus. Lo script controlla i
limiti per fascia, polarità e dimensione massima prima di aggiornare i
documenti.

Esecuzione dalla root del repository:

```sh
mongosh --file queries/embed_reviews_in_gioco_merged.js
```

Per ottenere i campi aggiornati del gioco:

```javascript
db.recensioni.aggregate([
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

**Corrispondenza in fase di import:** una scheda `games` può avere dati IGDB
per zero o un record; più schede `games` possono derivare dallo stesso record
IGDB.

**Chiave di provenienza:** durante l'ETL, `games.igdb_id` identifica il record
`giochi.id`. Il risultato embedded è materializzato in `merged_games`, senza
modificare in-place le collezioni sorgente.

**Modello scelto: embedding in `merged_games`.** La collezione combina la
scheda originale sotto `game` con gli attributi IGDB selezionati sotto
`igdb_additional`. In questo modo le letture del catalogo arricchito non
richiedono un `$lookup` fra `games` e `giochi`. `games.igdb_id` resta
identificativo di provenienza e può ripetersi: non imporre unicità né fondere
schede distinte che condividono l'ID.

Esempio schematico coerente con la struttura osservata:

```json
{
  "source": "games",
  "igdb_matched": true,
  "game": {
    "_id": "examplegame",
    "join_key": "examplegame",
    "title": "Example Game",
    "igdb_id": 12345
  },
  "igdb_additional": {
    "genres": ["Adventure"],
    "developers": ["Example Studio"],
    "franchises": [],
    "similar_games": []
  }
}
```

`merged_games` conserva anche i record non corrispondenti: documenti `games`
senza match IGDB e record IGDB-only, identificabili tramite `source` e
`igdb_matched`. Non collegare per titolo in assenza di una corrispondenza
verificata.

## 3. Speedrun e giochi

**Cardinalità prevista:** un gioco può avere zero o molte run; ogni run mappata
è associata a un gioco del catalogo.

**Stato attuale:** `speedruns.game_id` contiene l'identificativo del gioco su
Speedrun.com. Non esiste un collegamento diretto verificato verso `games`,
`giochi` o Steam.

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
completo, in documenti separati da `games`. `leaderboards` contiene una copia
limitata delle prime dieci run per rendere rapida la lettura richiesta da OP1.
L'array `top_runs` ha dimensione limitata, a differenza di un array con tutte
le run. La leaderboard è una vista derivata, non la fonte autorevole dei dati.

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
OP6 deve aggiornare `speedruns` e ricalcolare la top 10 della coppia
corrispondente. Se l'aggiornamento delle due collezioni non è atomico, la
procedura deve poter essere rieseguita senza duplicare la run o la classifica.
È preferibile ricalcolare la top 10 dallo storico per garantire l'ordine
corretto anche quando una run viene corretta o rimossa; `$push`/`$slice` da
soli non gestiscono tutti questi casi.

**Alternativa non adottata:** calcolare la top 10 leggendo e ordinando le run
storiche a ogni richiesta. È una baseline utile per confrontare le prestazioni,
ma per il workload scelto la lettura frequente di OP1 motiva la leaderboard
materializzata. Le misure vanno comunque riportate nella validazione del
progetto.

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

Anche `giochi.similar_games` è un array di ID IGDB, quindi rappresenta
collegamenti N:M tra giochi. Prima di usarli, verificare che ogni ID esista in
`giochi.id`; non convertirli in chiavi `games.join_key` senza una mappa
verificata.

## Controlli di integrità consigliati

1. Verificare che ogni `reviews.game.join_key` trovi un `games._id`; contare e
   riportare i riferimenti senza corrispondenza.
2. Durante l'ETL IGDB, verificare gli ID sorgente usati per incorporare i
   campi in `merged_games`; mantenere distinti i record non mappati.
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



## Relazioni N:M rappresentate come array

| Relazione | Perché è N:M | Rappresentazione attuale |
|---|---|---|
| Gioco ↔ Sviluppatore | Un gioco può avere più sviluppatori e uno sviluppatore può lavorare su più giochi | `games.developers[]` contiene nomi |
| Gioco ↔ Genere | Un gioco può avere più generi e un genere può appartenere a molti giochi | `games.genres[]` |
| Gioco ↔ Piattaforma | Un gioco può uscire su più piattaforme e ogni piattaforma ospita molti giochi | `games.platforms[]` |
| Gioco ↔ Collezione/franchise | Un gioco può appartenere a una collezione e una collezione può comprendere più giochi | `games.collections[]` |
| Gioco ↔ Gioco simile | Un gioco può indicarne molti e lo stesso gioco può essere indicato da molti altri | `similar_games[]` nella fonte IGDB, se mantenuta |

Questi array sono dati embedded nel documento del gioco e non relazioni tra
collezioni autonome. Per esempio, `games.developers[]` esprime logicamente
un'associazione N:M, ma contiene nomi e non riferimenti a documenti
`developers`.

Per il workload attuale gli array restano incorporati in `games`: sono utili
alle aggregazioni di OP5 e non sono liste di eventi in crescita illimitata.
Collezioni autonome come `developers` o `platforms` non fanno parte del modello
concordato; si introdurrebbero solo se tali entità dovessero avere attributi e
operazioni indipendenti.

## Riepilogo delle scelte

- **Dati IGDB–gioco:** embedding dei campi IGDB utili in `merged_games`;
  `game.igdb_id` conserva la provenienza e `giochi` resta il catalogo IGDB
  sorgente.
- **Gioco–recensioni:** relazione 1:N e pattern ibrido: il corpus completo
  resta in `recensioni`; `gioco_merged.reviews` contiene al massimo 12
  esempi per ID IGDB: fino a sei recensioni critiche Metacritic/OpenCritic,
  selezionate per fascia, e fino a sei recensioni Steam positive/negative.
- **Gioco–speedrun:** relazione 1:N tramite `speedrun.game_join_key`, da
  aggiungere solo dopo una mappatura verificata; le run restano in `speedrun`.
- **Speedrun–leaderboard:** modello ibrido previsto; lo storico resta in `speedrun` e
  `leaderboards` conserva una top 10 derivata per gioco/categoria.
- **Gioco–attributi N:M:** array embedded in `games`, senza collezioni separate
  per sviluppatori, generi, piattaforme o collezioni.

Nel database, `games` e `giochi` sono le collezioni sorgente e `gioco_merged`
consolida i dati per ID IGDB. `recensioni` e `speedrun` sono le collezioni
separate per i dati voluminosi; `reviews` è il campione embedded
limitato. `leaderboards` è prevista dal modello ibrido, ma non era presente al
momento del controllo.