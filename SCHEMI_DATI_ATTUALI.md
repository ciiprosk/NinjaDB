# Schemi attuali dei dati

Questo documento descrive i file presenti nel workspace e il loro ruolo nel
progetto. I file grezzi restano separati: `reviews.jsonl` e' l'export arricchito
per MongoDB, mentre `games.json`, `igdb_clean.json` e `speedruns_clean.json`
sono collezioni distinte.

## Riepilogo dei file

| File | Formato | Dimensione/numero record noto | Ruolo |
| --- | --- | ---: | --- |
| `DMS_project/mongodb_ready/reviews.jsonl` | JSON Lines, Extended JSON | 5.702.092 documenti; circa 5,83 GB | Una recensione per documento, arricchita con i dati del gioco disponibili |
| `reviews.json` | Array JSON | 5.702.092 recensioni | Corpus sorgente delle recensioni |
| `speedruns_clean.json` | JSON Lines | 5.001.253 run | Risultati individuali di Speedrun.com |
| `games.json` | Array JSON | 770.874 giochi | Catalogo integrato usato come raccolta principale dei giochi |
| `igdb_clean.json` | Array JSON | 386.555 giochi IGDB | Catalogo IGDB e metadati di riferimento |

JSON Lines significa che ogni riga e' un documento JSON indipendente; il file
non e' racchiuso in un array `[...]`. In `reviews.jsonl`, `$oid` e `$date` sono
valori Extended JSON che `mongoimport` converte rispettivamente in ObjectId e
Date BSON.

## `reviews.jsonl`: recensioni arricchite

Il file contiene un documento per ogni record di `reviews.json`. Non incorpora
le recensioni campione presenti nei file Steam grezzi, per evitare duplicati.
I file Steam in `raw` sono usati come supporto per la classificazione dei giochi
e per i collegamenti ad AppID, non come ulteriore sorgente di testi di review.

### Struttura

| Campo | Tipo/forma | Significato |
| --- | --- | --- |
| `_id` | ObjectId Extended JSON; stringa hash se l'ID sorgente manca | Identificatore del documento |
| `game` | Oggetto | Identificativi, coorte e generi del gioco collegato |
| `game.join_key` | Stringa | Chiave usata per collegare la recensione al catalogo `games` |
| `game.igdb_id` | Intero o `null` | ID IGDB associato al gioco |
| `game.steam_appid` | Intero o `null` | AppID Steam, aggiunto soltanto con un collegamento non ambiguo |
| `game.game_type` | Array di stringhe | Coorti riconosciute, per esempio `steam_indie_tag` e `critic_selected` |
| `game.genres` | Array di stringhe | Generi da `games.json`, con fallback a IGDB |
| `game.steam_appid_match_status` | Stringa | Esito del collegamento all'AppID |
| `game.game_type_match_status` | Stringa | Esito della classificazione della coorte |
| `source` | Stringa | Fonte normalizzata: `steam`, `metacritic`, `opencritic` o `unknown` |
| `source_type` | Stringa | Tipo di autore: `user`, `critic` o `unknown` |
| `source_original` | Stringa | Valore originale del campo fonte |
| `score` | Oggetto | Punteggio originale e, se possibile, forma normalizzata |
| `score.raw` | Valore originale | Score numerico o raccomandazione booleana Steam |
| `score.kind` | Stringa | `numeric` oppure `recommendation` |
| `score.normalized_100` | Numero o `null` | Score convertibile sulla scala 0-100 |
| `date` | Extended JSON `$date`, opzionale | Data valida convertita in UTC |
| `date_raw` | Valore originale, opzionale | Data che non e' stato possibile convertire |
| `text` | Stringa, opzionale | Testo da `review_text` o `quote` |
| `author` | Stringa, opzionale | Autore della recensione |
| `publication_name` | Stringa, opzionale | Testata o pubblicazione |
| `platform` | Stringa, opzionale | Piattaforma indicata dalla fonte |
| `voted_up` | Booleano, opzionale | Raccomandazione Steam originale |
| `playtime_forever_hours` | Numero, opzionale | Ore giocate dall'autore, se presenti |

Le varianti `metacritic_user` e `metacritic_users` diventano `source:
"metacritic"` e `source_type: "user"`. `metacritic_critic` diventa
`metacritic`/`critic`; OpenCritic diventa `opencritic`/`critic`; Steam diventa
`steam`/`user`.

Esempio schematico:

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
```

Lo score originale viene conservato. Per Steam, `voted_up` e' una
raccomandazione positiva/negativa, non un voto numerico. Per le altre fonti la
normalizzazione e' valorizzata quando il valore numerico o una frazione come
`9/10` e' convertibile; prima di confrontare le fonti bisogna comunque
verificare che le scale siano comparabili.

I valori di `game_type` sono etichette di coorte, non una classificazione
universale indie/non-indie. `steam_indie_tag` indica l'appartenenza al campione
raccolto dal tag Indie di Steam; `critic_selected` indica la coorte derivata
dalla selezione di titoli Metacritic. Le due etichette possono coesistere.
Un array vuoto indica che non e' stata assegnata una coorte, non che il gioco
sia certamente non indie. Titoli ambigui sono lasciati non classificati.

## `speedruns_clean.json`: run Speedrun.com

Il file e' JSON Lines nonostante l'estensione `.json`: una riga corrisponde a
una run.

| Campo | Tipo/forma | Significato |
| --- | --- | --- |
| `_id` | Stringa | ID della run su Speedrun.com |
| `game_id` | Stringa | ID del gioco su Speedrun.com |
| `category_id` | Stringa | ID della categoria della run |
| `player_id` | Stringa | ID del giocatore |
| `primary_time_s` | Numero | Tempo principale in secondi |
| `video_url` | Stringa o `null` | Video associato alla run |
| `date` | Stringa `YYYY-MM-DD` | Data della run |
| `platform_id` | Stringa o `null` | ID della piattaforma su Speedrun.com |
| `emulated` | Booleano | Indica se la run e' stata eseguita in emulazione |
| `region_id` | Stringa o `null` | ID della regione su Speedrun.com |

Gli ID `game_id`, `category_id`, `player_id` e `platform_id` appartengono a
Speedrun.com. Non sono ID IGDB o AppID Steam. Nei documenti esaminati non e'
presente un campo di verifica/stato della run: prima di descrivere un campione
come "verificato", controllare la procedura che ha prodotto il file.

## `games.json`: catalogo integrato

Ogni elemento dell'array e' una scheda di gioco costruita integrando
informazioni e metriche di piu' fonti.

| Campo | Tipo/forma | Significato |
| --- | --- | --- |
| `_id` | Stringa | Identificatore interno; nel dataset coincide con `join_key` |
| `join_key` | Stringa | Chiave normalizzata usata anche dalle recensioni |
| `title` | Stringa | Titolo visualizzato |
| `igdb_id` | Intero o `null` | Collegamento al record IGDB |
| `release_date` | Stringa ISO o `null` | Data di uscita |
| `genres`, `themes` | Array di stringhe | Generi e temi |
| `platforms` | Array di stringhe | Piattaforme |
| `developers`, `publishers` | Array di stringhe | Sviluppatori ed editori |
| `characters`, `collections` | Array di stringhe | Personaggi e collezioni |
| `esrb_rating` | Stringa o `null` | Classificazione ESRB |
| `metacritic` | Oggetto | `metascore`, `metascore_count`, `userscore`, `userscore_count` |
| `opencritic` | Oggetto | `average_score`, `reviews_count` |
| `steam` | Oggetto | Score, metriche di popolarita'/gioco e `top_reviews` |
| `hltb` | Oggetto | Conteggi e tempi di completamento HowLongToBeat |

Nel sotto-documento `steam` possono comparire `metascore`, `userscore`,
`peak_ccu`, `median_playtime_forever`, `total_positive`, `total_negative`,
`total_reviews`, `positive_ratio`, `top_reviews` e
`is_metacritic_fallback`. I campi possono essere nulli. Prima di trattare una
metrica come dato raccolto direttamente da Steam, controllare
`is_metacritic_fallback`.

Nel sotto-documento `hltb` sono presenti conteggi come `count_playing`,
`count_backlog`, `count_comp`, `count_retired` e `count_total`, oltre ai tempi
`comp_main`, `comp_plus`, `comp_100` e alle rispettive mediane. I tempi sono
espressi in secondi. `platform_breakdown` contiene tempi suddivisi per
piattaforma.

Nel dataset esaminato `_id`/`join_key` e' univoco. `igdb_id`, invece, puo'
comparire in piu' schede: conservare i diversi record/varianti e non imporre
un'unicita' su `games.igdb_id`.

## `igdb_clean.json`: catalogo IGDB

Ogni elemento e' un record IGDB ripulito, con metadati e relazioni di catalogo.

| Campo | Tipo/forma | Significato |
| --- | --- | --- |
| `id` | Intero | ID IGDB; univoco nel file |
| `name` | Stringa | Nome del gioco in IGDB |
| `join_key` | Stringa | Chiave normalizzata per confronti di titolo; non univoca |
| `first_release_date` | Stringa ISO o `null` | Prima data di uscita IGDB |
| `genres`, `themes` | Array di stringhe | Generi e temi IGDB |
| `platforms` | Array di stringhe | Piattaforme IGDB |
| `developers` | Array di stringhe | Sviluppatori |
| `collections`, `franchises` | Array di stringhe | Collezioni e franchise |
| `characters` | Array di stringhe | Personaggi associati |
| `similar_games` | Array di interi | ID IGDB di giochi simili |

La relazione affidabile fra i due cataloghi e' `games.igdb_id = igdb_clean.id`.
La relazione puo' essere molti-a-uno: piu' schede di `games` possono puntare
allo stesso gioco IGDB. `igdb_clean.join_key` e' utile per generare candidati,
ma non deve essere usato come chiave univoca.

## Relazioni tra le collezioni

| Da | A | Regola e limite |
| --- | --- | --- |
| `reviews.game.join_key` | `games.join_key` (anche `games._id` nel dataset attuale) | Collegamento della recensione alla scheda del gioco |
| `games.igdb_id` | `igdb_clean.id` | Collegamento canonico IGDB; possono esserci piu' schede `games` per un ID |
| `speedruns_clean.game_id` | Nessun collegamento diretto | ID Speedrun.com; serve una mappa verificata verso IGDB o `games` |
| `reviews.game.steam_appid` | Nessun collegamento garantito | AppID aggiunto soltanto quando il matching Steam e' non ambiguo |

## Analisi possibili con `games` e IGDB

1. **Segmentazione del mercato:** contare giochi per genere, tema, piattaforma,
   anno di uscita, sviluppatore, editore, collezione o franchise.
2. **Confronto della ricezione critica:** confrontare metascore, userscore e
   media OpenCritic, mantenendo distinti i punteggi e tenendo conto del numero
   di valutazioni.
3. **Popolarita' e qualita':** mettere in relazione score e conteggi di review
   con `steam.peak_ccu`, recensioni positive/negative, dati HLTB e conteggi di
   giocatori. Usare `is_metacritic_fallback` per distinguere i dati Steam dai
   valori di fallback.
4. **Esperienza e durata:** confrontare tempi HLTB per genere, piattaforma o
   franchise; convertire i secondi in minuti/ore solo per la presentazione.
5. **Arricchimento e controllo qualita':** usare IGDB come riferimento per
   generi, temi, piattaforme, sviluppatori e date mancanti; misurare quanti
   giochi non hanno `igdb_id` o metadati collegati.
6. **Esplorazione di franchise e somiglianze:** usare `collections`,
   `franchises` e `similar_games` per costruire relazioni e raccomandazioni.
   Gli ID in `similar_games` sono ID IGDB; verificare che esistano nel dataset
   prima di creare collegamenti.
7. **Analisi a grafo in Neo4j:** creare nodi `Game`, `Genre`, `Platform`,
   `Developer`, `Publisher` e `Franchise`, collegandoli tramite i campi array
   e gli ID verificati. Le somiglianze IGDB possono diventare relazioni
   `SIMILAR_TO`.
8. **Analisi recensioni per genere:** collegare recensioni e giochi tramite
   `join_key`, quindi confrontare fonte, audience e `score.normalized_100`.
   Le recensioni Steam, basate su raccomandazione, vanno analizzate
   separatamente dai punteggi numerici.

Per un confronto indie/non-indie serve prima una classificazione completa e
verificata. `game_type` in `reviews.jsonl` rappresenta le coorti riconosciute
dal matching attuale; i record non classificati non equivalgono a giochi
non-indie. Anche il collegamento Speedrun.com richiede una mappa separata.
