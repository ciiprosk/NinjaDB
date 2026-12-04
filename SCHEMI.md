
# Schemi attuali dei dati

Questo documento descrive i file sorgente presenti nel workspace, le collezioni
effettive nel database MongoDB locale `ninjaDB` e le relazioni che intercorrono
tra di essi.

---

## Panoramica: File sorgente vs Collezioni `ninjaDB`

I file grezzi e puliti nel filesystem restano distinti dalle collezioni fisiche
e derivate presenti nel database MongoDB `ninjaDB`.

### File nel workspace

| File | Formato | Record / Dimensione | Ruolo |
| --- | --- | ---: | --- |
| `DMS_project/mongodb_ready/reviews.jsonl` | JSON Lines, Extended JSON | 5.702.092 (~5,83 GB) | Export arricchito delle recensioni pronto per `mongoimport` |
| `reviews.json` | Array JSON | 5.702.092 | Corpus sorgente delle recensioni |
| `speedruns_clean.json` | JSON Lines | 5.001.253 | Risultati individuali delle run da Speedrun.com |
| `games.json` | Array JSON | 770.874 | Catalogo integrato multi-fonte |
| `igdb_clean.json` | Array JSON | 386.555 | Catalogo IGDB ripulito e metadati di riferimento |

> **Nota sul formato:** JSON Lines (`.jsonl` e `speedruns_clean.json`) indica che
> ogni riga è un documento JSON indipendente (senza array `[...]` esterno). In
> `reviews.jsonl`, `$oid` e `$date` sono valori Extended JSON convertiti da
> `mongoimport` rispettivamente in `ObjectId` e `Date` BSON.

### Collezioni in MongoDB (`ninjaDB`)

| Collezione | Tipo | Documenti | Origine e stato |
| --- | --- | ---: | --- |
| `games` | Fisica | 770.874 | Importata da `games.json` |
| `giochi` | Fisica | 386.555 | Importata da `igdb_clean.json` |
| `recensioni` | Fisica | 6.473.492 | Importata direttamente tramite MongoDB Compass e ripulita con `queries/clean_reviews.js` |
| `speedrun` | Fisica | 5.001.253 | Importata da `speedruns_clean.json` |
| `gioco_merged` | Derivata | 386.555 | Aggregazione canonica per ID IGDB; include campioni di recensioni embedded in 53.033 documenti |
| `leaderboards` | Pianificata | — | *Non ancora creata (schema da definire)* |

---

## 1. Recensioni: `reviews.jsonl` e `ninjaDB.recensioni`

Il file `reviews.jsonl` contiene un documento per ogni record di `reviews.json`
e non incorpora le recensioni campione presenti nei file Steam grezzi per
evitare duplicati (i file Steam in `raw` sono usati solo per la classificazione
e il collegamento ad AppID). La collezione `ninjaDB.recensioni` (6.473.492
documenti) è stata popolata tramite importazione diretta su MongoDB Compass e
successivamente normalizzata.

### Schema di `reviews.jsonl` (sorgente)

| Campo | Tipo | Significato |
| --- | --- | --- |
| `_id` | `ObjectId` / `String` | Identificatore del documento (stringa hash se l'ID sorgente manca) |
| `game` | `Object` | Identificativi, coorte e generi del gioco collegato |
| `game.join_key` | `String` | Chiave normalizzata per il collegamento a `games` |
| `game.igdb_id` | `Int` \| `null` | ID IGDB associato al gioco |
| `game.steam_appid` | `Int` \| `null` | AppID Steam, valorizzato solo con match non ambiguo |
| `game.game_type` | `Array<String>` | Etichette di coorte riconosciute (es. `steam_indie_tag`, `critic_selected`) |
| `game.genres` | `Array<String>` | Generi da `games.json`, con fallback a IGDB |
| `game.steam_appid_match_status` | `String` | Esito del collegamento all'AppID |
| `game.game_type_match_status` | `String` | Esito della classificazione della coorte |
| `source` | `String` | Fonte normalizzata: `steam`, `metacritic`, `opencritic` o `unknown` |
| `source_type` | `String` | Tipo di autore: `user`, `critic` o `unknown` |
| `source_original` | `String` | Valore originale del campo fonte |
| `score` | `Object` | Punteggio originale e forma normalizzata |
| `score.raw` | `Number` \| `Boolean` | Score numerico o raccomandazione booleana Steam |
| `score.kind` | `String` | `numeric` oppure `recommendation` |
| `score.normalized_100` | `Number` \| `null` | Score convertibile sulla scala 0-100 |
| `date` | `Date` (opz.) | Data valida convertita in UTC |
| `date_raw` | `String` (opz.) | Data originale non convertibile |
| `text` | `String` (opz.) | Testo da `review_text` o `quote` |
| `author` | `String` (opz.) | Autore della recensione |
| `publication_name` | `String` (opz.) | Testata o pubblicazione |
| `platform` | `String` (opz.) | Piattaforma indicata dalla fonte |
| `voted_up` | `Boolean` (opz.) | Raccomandazione Steam originale |
| `playtime_forever_hours` | `Number` (opz.) | Ore giocate dall'autore, se presenti |

#### Trasformazioni applicate in `ninjaDB.recensioni` (`queries/clean_reviews.js`)
Rispetto al file sorgente, nella collezione MongoDB sono state applicate le
seguenti pulizie:
* Rimossi `source_original` (quando coerente con `source`/`source_type`) e `score.kind` (quando deducibile dalla fonte).
* Per Steam, rimosso `score.raw` quando coincidente con `voted_up`.
* Rimosso `game.genres` (recuperabile tramite `join_key` o `igdb_id`).
* Rimossi i campi `game.steam_appid` nulli e il campo `game.steam_appid_match_status`.
* Mantenuti `game.join_key`, `game.igdb_id`, `game.game_type` e `game.game_type_match_status`.

#### Esempio (`reviews.jsonl`)
```json
{
  "_id": {"$oid": "0123456789abcdef01234567"},
  "game": {
    "join_key": "examplegame",
    "igdb_id": 12345,
    "steam_appid": null,
    "game_type": ["steam_indie_tag"],
    "genres": ["Adventure", "RPG"],
    "steam_appid_match_status": "no_reliable_steam_appid_match",
    "game_type_match_status": "matched_exact_normalized_title"
  },
  "source": "steam",
  "source_type": "user",
  "source_original": "steam",
  "score": {
    "raw": true,
    "kind": "recommendation",
    "normalized_100": null
  },
  "text": "Testo della recensione",
  "voted_up": true
}
````

#### Regole semantiche su punteggi e coorti

- **Normalizzazione fonti:** `metacritic_user`/`metacritic_users` → `metacritic`/`user`; `metacritic_critic` → `metacritic`/`critic`; `OpenCritic` → `opencritic`/`critic`; `Steam` → `steam`/`user`.
    
- **Scale non direttamente comparabili:** Steam usa una raccomandazione booleana (`voted_up`), non un voto numerico. Le altre fonti valorizzano `score.normalized_100` quando convertibili (es. frazioni `9/10`), ma prima di aggregare fonti diverse va verificata la comparabilità delle scale.
    
- **Significato di `game_type`:** Indica le coorti riconosciute dal matching (`steam_indie_tag` dal tag Indie di Steam; `critic_selected` dalla selezione Metacritic; possono coesistere), non una classificazione binaria universale indie/non-indie. Un array vuoto o mancante significa **non classificato** (spesso per titoli ambigui indicati in `game_type_match_status`), non "non-indie".
    

## 2. Catalogo integrato: `games.json` e `ninjaDB.games`

Ogni documento è una scheda di gioco costruita integrando metadati e metriche di

più fonti. `_id` e `join_key` coincidono e sono univoci; `igdb_id` può invece

comparire in più schede (relazione molti-a-uno verso IGDB).

  

### Schema

|**Campo**|**Tipo**|**Significato**|
|---|---|---|
|`_id` / `join_key`|`String`|Chiave normalizzata univoca usata per il collegamento con le recensioni|
|`title`|`String`|Titolo visualizzato|
|`igdb_id`|`Int` \| `null`|Collegamento al record IGDB (non univoco in `games`)|
|`release_date`|`String` (ISO) \| `null`|Data di uscita|
|`genres`, `themes`|`Array<String>`|Generi e temi|
|`platforms`|`Array<String>`|Piattaforme|
|`developers`, `publishers`|`Array<String>`|Sviluppatori ed editori|
|`characters`, `collections`|`Array<String>`|Personaggi e collezioni|
|`esrb_rating`|`String` \| `null`|Classificazione ESRB|
|`metacritic`|`Object`|`metascore`, `metascore_count`, `userscore`, `userscore_count`|
|`opencritic`|`Object`|`average_score`, `reviews_count`|
|`steam`|`Object`|`metascore`, `userscore`, `peak_ccu`, `median_playtime_forever`, `total_positive`, `total_negative`, `total_reviews`, `positive_ratio`, `top_reviews`, `is_metacritic_fallback`|
|`hltb`|`Object`|Conteggi (`count_playing`, `count_backlog`, `count_comp`, `count_retired`, `count_total`), tempi medi e mediani in **secondi** (`comp_main`, `comp_main_med`, `comp_plus`, `comp_plus_med`, `comp_100`, `comp_100_med`) e `platform_breakdown`|

> **Avvertenza sui dati Steam:** Prima di considerare un campo in `steam` come
> 
> metrica nativa Steam, verificare sempre `is_metacritic_fallback` (`true`
> 
> indica che i punteggi sono stati ereditati da Metacritic).
> 
>   

## 3. Catalogo di riferimento: `igdb_clean.json` e `ninjaDB.giochi`

Contiene i record IGDB ripuliti. Il campo `id` è intero e univoco.

  

### Schema

|**Campo**|**Tipo**|**Significato**|
|---|---|---|
|`id`|`Int`|ID IGDB univoco|
|`name`|`String`|Nome ufficiale del gioco in IGDB|
|`join_key`|`String`|Chiave normalizzata per confronti di titolo (non univoca)|
|`first_release_date`|`String` (ISO) \| `null`|Prima data di uscita IGDB|
|`genres`, `themes`|`Array<String>`|Generi e temi IGDB|
|`platforms`|`Array<String>`|Piattaforme IGDB|
|`developers`|`Array<String>`|Sviluppatori|
|`collections`, `franchises`|`Array<String>`|Collezioni e franchise|
|`characters`|`Array<String>`|Personaggi associati|
|`similar_games`|`Array<Int>`|Lista di ID IGDB di giochi simili|

## 4. Collezione derivata: `ninjaDB.gioco_merged`

Collezione consolidata costruita attorno all'identificativo canonico IGDB

(386.555 documenti), che unisce i metadati di `giochi` alle metriche aggregate

provenienti dalle schede collegate in `games` e incorpora un campione di

recensioni in **53.033** documenti.

  

### Schema

|**Campo**|**Tipo**|**Significato**|
|---|---|---|
|`_id`|`Int`|ID IGDB univoco (corrisponde a `giochi.id`)|
|`join_key`|`String`|Chiave normalizzata principale|
|`igdb`|`Object`|Metadati anagrafici da IGDB (`name`, `first_release_date`, `genres`, `platforms`, `themes`, `collections`, `franchises`, `developers`)|
|`hltb`|`Object`|Metriche HowLongToBeat (conteggi, tempi in secondi e array `platform_breakdown`)|
|`metacritic`|`Object`|Punteggi e conteggi Metacritic|
|`steam`|`Object`|Metriche Steam e flag `is_metacritic_fallback`|
|`opencritic`|`Object`|Punteggi e conteggi OpenCritic|
|`games_source_join_keys`|`Array<String>`|Elenco delle `join_key` di `games` aggregate in questo record IGDB|
|`reviews`|`Object`|Campioni embedded suddivisi in `critic_reviews` (con `review_id` riferito a `recensioni._id`, `bucket`, `source`, `source_type`, `score`, `text`) e `steam_users`|

#### Esempio (`ninjaDB.gioco_merged`)

JSON

```
{
  "_id": 1,
  "join_key": "thiefiithemetalage",
  "igdb": {
    "name": "Thief II: The Metal Age",
    "first_release_date": "2000-03-21T00:00:00+00:00",
    "genres": ["Shooter", "Simulator", "Adventure"],
    "platforms": ["PC (Microsoft Windows)"],
    "themes": ["Action", "Fantasy", "Stealth"],
    "collections": ["Thief"],
    "franchises": [],
    "developers": ["Looking Glass Studios", "Eidos Interactive"]
  },
  "hltb": {
    "count_playing": 42,
    "count_backlog": 4985,
    "count_comp": 502,
    "count_retired": 195,
    "count_total": 6633,
    "comp_main": 72610,
    "comp_main_med": 72000,
    "comp_plus": 95708,
    "comp_plus_med": 92310,
    "comp_100": 132314,
    "comp_100_med": 132750,
    "platform_breakdown": [
      {
        "platform_comp_main": 7249,
        "platform_comp_plus": 10800,
        "platform_comp_100": 0,
        "platform_comp_low": 3480,
        "platform_comp_high": 16200
      }
    ]
  },
  "metacritic": {
    "metascore": 87,
    "metascore_count": 18,
    "userscore": 88,
    "userscore_count": 285
  },
  "steam": {
    "metascore": 87,
    "userscore": 88,
    "is_metacritic_fallback": false,
    "peak_ccu": 12,
    "median_playtime_forever": 32
  },
  "opencritic": {
    "average_score": 87.62,
    "reviews_count": 42
  },
  "games_source_join_keys": [
    "thiefiithemetalage_2000",
    "thiefiithemetalage"
  ],
  "reviews": {
    "critic_reviews": [
      {
        "review_id": {"$oid": "6b05c51fa0a92247708e2b1f"},
        "bucket": "critic_high",
        "source": "opencritic",
        "source_type": "critic",
        "score": {"raw": 95, "normalized_100": 95},
        "text": "Intriguing, delightful, spooky and thoroughly enjoyable."
      }
    ],
    "steam_users": []
  }
}
```

## 5. Run Speedrun.com: `speedruns_clean.json` e `ninjaDB.speedrun`

File JSON Lines (una riga per run) importato nella collezione `speedrun`.

  

### Schema

|**Campo**|**Tipo**|**Significato**|
|---|---|---|
|`_id`|`String`|ID della run su Speedrun.com|
|`game_id`|`String`|ID del gioco su Speedrun.com|
|`category_id`|`String`|ID della categoria della run|
|`player_id`|`String`|ID del giocatore su Speedrun.com|
|`primary_time_s`|`Number`|Tempo principale in secondi|
|`video_url`|`String` \| `null`|Video associato alla run|
|`date`|`String` (`YYYY-MM-DD`)|Data della run|
|`platform_id`|`String` \| `null`|ID della piattaforma su Speedrun.com|
|`emulated`|`Boolean`|Indica se la run è stata eseguita in emulazione|
|`region_id`|`String` \| `null`|ID della regione su Speedrun.com|

> **Nota:** Tutti gli ID (`game_id`, `category_id`, `player_id`, `platform_id`)
> 
> sono identificativi interni di Speedrun.com, non ID IGDB o AppID Steam. Non
> 
> è presente un campo di stato verifica: controllare la pipeline di estrazione
> 
> prima di qualificare le run come "verificate".
> 
>   

## 6. Collezione `ninjaDB.leaderboards`

_Stato: Non ancora creata — schema e pipeline di aggregazione da definire._

  

## Relazioni tra le collezioni e copertura dati

|**Da**|**A**|**Regola e vincoli**|
|---|---|---|
|`recensioni.game.join_key`|`games.join_key` (`games._id`)|Collegamento della recensione alla scheda del gioco|
|`games.igdb_id`|`giochi.id` / `gioco_merged._id`|Collegamento canonico IGDB (relazione molti-a-uno: più schede `games` possono puntare allo stesso ID IGDB)|
|`gioco_merged.reviews.*.review_id`|`recensioni._id`|Riferimento diretto alle recensioni campionate|
|`speedrun.game_id`|_Nessun collegamento diretto_|Richiede una tabella di mapping verificata verso `games` o `giochi`|
|`recensioni.game.steam_appid`|_Nessun collegamento garantito_|Valorizzato solo quando il matching Steam è non ambiguo|

### Statistiche di copertura (`games` ↔ `giochi` / IGDB)

Dall'analisi incrociata tra i due cataloghi emergono le seguenti metriche di

copertura:

- **Schede `games` collegate a un ID IGDB valido:** 652.262 su 770.874 (84,6%). Di queste, **288.986** (44,3%) possiedono almeno una metrica aggiuntiva valorizzata (HLTB: 238.983; Steam nativo non-fallback: 247.169; Metacritic: 26.512; OpenCritic: 13.432 — categorie parzialmente sovrapposte).
    
- **Schede `games` non collegate a IGDB:** 118.574 sono prive di `igdb_id`, mentre 38 hanno un `igdb_id` non presente in `igdb_clean.json`. Complessivamente, **407.562** schede in `games` hanno almeno una metrica aggiuntiva (incluse quelle senza `igdb_id`).
    
- **Record IGDB senza corrispondenza in `games`:** 3.855 record su 386.555 non sono referenziati da alcuna scheda di `games`.
    

## Analisi supportate dal modello dati

1. **Segmentazione del mercato:** Conteggio giochi per genere, tema, piattaforma, anno di uscita, sviluppatore, editore, collezione o franchise.
    
2. **Confronto della ricezione critica:** Confronto tra `metascore`, `userscore` e `opencritic.average_score`, mantenendo separati i punteggi e pesandoli per il numero di valutazioni.
    
3. **Popolarità e qualità:** Correlazione tra punteggi, conteggi review, `steam.peak_ccu` e dati HLTB (filtrando `is_metacritic_fallback: false` per i dati nativi Steam).
    
4. **Esperienza e durata:** Confronto dei tempi HLTB (`comp_main`, `comp_plus`, `comp_100`) per genere, piattaforma o franchise (convertendo i secondi in ore solo in fase di presentazione).
    
5. **Arricchimento e data quality:** Uso di `giochi` (IGDB) come riferimento per colmare metadati mancanti in `games` e misurare la copertura degli ID.
    
6. **Esplorazione di franchise e somiglianze:** Costruzione di raccomandazioni tramite `collections`, `franchises` e `similar_games` (verificando l'esistenza degli ID IGDB di destinazione).
    
7. **Analisi a grafo in Neo4j:** Modellazione dei nodi `Game`, `Genre`, `Platform`, `Developer`, `Publisher` e `Franchise`, con archi `SIMILAR_TO` derivati da `similar_games`.
    
8. **Analisi recensioni per genere e coorte:** Join tra `recensioni` e `games`/`gioco_merged` tramite `join_key` o `igdb_id`, analizzando separatamente le raccomandazioni booleane Steam (`voted_up`) dai voti numerici (`score.normalized_100`).