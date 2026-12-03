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

La tabella descrive il JSONL sorgente. Nella collezione MongoDB
`ninjaDB.recensioni`, la pulizia eseguita con `queries/clean_reviews.js` ha
rimosso `source_original` quando coerente con `source`/`source_type` e
`score.kind` quando deducibile dalla fonte. Per Steam ha rimosso `score.raw`
solo quando coincideva con `voted_up`. `game.join_key`, `game.igdb_id`,
`game.game_type` e `game.game_type_match_status` sono stati mantenuti.
`game.genres` è stato rimosso dopo aver verificato che sia recuperabile tramite
`game.join_key` o `game.igdb_id`; gli AppID Steam valorizzati sono stati
mantenuti, mentre i nulli e il relativo stato di match sono stati rimossi. Un
`game.game_type` vuoto o mancante resta non classificato, non significa
"non-indie".

I valori di `game_type` sono etichette di coorte, non una classificazione
universale indie/non-indie. `steam_indie_tag` indica l'appartenenza al campione
raccolto dal tag Indie di Steam; `critic_selected` indica la coorte derivata
dalla selezione di titoli Metacritic. Le due etichette possono coesistere.
Un array vuoto indica che non e' stata assegnata una coorte, non che il gioco
sia certamente non indie. Titoli ambigui sono lasciati non classificati.
`game_type_match_status` descrive l'esito e l'affidabilita' del matching, non
una categoria: per esempio, `ambiguous_game_title` significa che
l'associazione non e' stata risolta con sufficiente certezza. `critic_selected`
non significa "non indie". Si possono identificare come appartenenti alla
coorte Indie Steam i giochi con `steam_indie_tag`, ma l'assenza dell'etichetta
non permette di concludere che siano non-indie.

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


## RELAZIONE TRA GAMES E IGDB
Ran terminal command: python - <<'PY'
from pathlib import Path
root = Path('/home/rosa/Scaricati/igdb_clean-20261130T145225Z-1-001/igdb_clean')
for name in ('games.json', 'igdb.json'):
    p = root / name
    print(name, 'exists=', p.exists(), 'bytes=', p.stat().st_size if p.exists() else None)
try:
    import ijson
    print('ijson available:', ijson.__version__)
except ImportError:
    print('ijson unavailable')
PY

Calcolo i conteggi sui due cataloghi locali: quante schede `games` hanno un ID IGDB corrispondente e quante hanno metriche aggiuntive valorizzate (HLTB, Metacritic, OpenCritic e Steam). Distinguo anche gli ID non corrispondenti e i valori Steam di fallback.

Ran terminal command: python - <<'PY'
import json
from collections import Counter
from pathlib import Path

root = Path('/home/rosa/Scaricati/igdb_clean-20261130T145225Z-1-001/igdb_clean')
decoder = json.JSONDecoder()

def json_array_items(path, chunk_size=4 * 1024 * 1024):
    with path.open('r', encoding='utf-8') as f:
        buffer = ''
        pos = 0
        eof = False
        started = False
        while True:
            while pos >= len(buffer) and not eof:
                buffer = f.read(chunk_size)
                pos = 0
                eof = not buffer
            while pos < len(buffer) and buffer[pos].isspace():
                pos += 1
            if not started:
                if pos >= len(buffer):
                    if eof:
                        raise ValueError(f'JSON vuoto: {path}')
                    continue
                if buffer[pos] != '[':
                    raise ValueError(f'Atteso array JSON in {path}')
                pos += 1
                started = True
            while True:
                while pos < len(buffer) and (buffer[pos].isspace() or buffer[pos] == ','):
                    pos += 1
                if pos < len(buffer):
                    break
                if eof:
                    raise ValueError(f'Array JSON non terminato: {path}')
                buffer = buffer[pos:] + f.read(chunk_size)
                pos = 0
                eof = len(buffer) == 0
            if buffer[pos] == ']':
                return
            while True:
                try:
                    item, end = decoder.raw_decode(buffer, pos)
                    break
                except json.JSONDecodeError:
                    if eof:
                        raise
                    tail = buffer[pos:]
                    buffer = tail + f.read(chunk_size)
                    pos = 0
                    eof = len(buffer) == len(tail)
            pos = end
            yield item
            if pos > chunk_size:
                buffer = buffer[pos:]
                pos = 0


def meaningful(value):
    if value is None or value is False:
        return False
    if isinstance(value, (str, list, dict)):
        return bool(value)
    return True

igdb_ids = set()
igdb_records = 0
igdb_id_duplicates = 0
for doc in json_array_items(root / 'igdb.json'):
    igdb_records += 1
    key = doc.get('id')
    if key is not None:
        if key in igdb_ids:
            igdb_id_duplicates += 1
        igdb_ids.add(key)
print(f'igdb_records={igdb_records}')
print(f'igdb_distinct_ids={len(igdb_ids)}')
print(f'igdb_duplicate_id_rows={igdb_id_duplicates}')

stats = Counter()
enrichment_fields = {
    'hltb': ('count_playing', 'count_backlog', 'count_comp', 'count_retired', 'count_total', 'comp_main', 'comp_main_med', 'comp_plus', 'comp_plus_med', 'comp_100', 'comp_100_med'),
    'metacritic': ('metascore', 'metascore_count', 'userscore', 'userscore_count'),
    'opencritic': ('average_score', 'reviews_count'),
    'steam': ('peak_ccu', 'median_playtime_forever', 'total_positive', 'total_negative', 'total_reviews', 'positive_ratio'),
}
all_igdb_refs = set()
games_igdb_counts = Counter()
for doc in json_array_items(root / 'games.json'):
    stats['games_records'] += 1
    gid = doc.get('igdb_id')
    if gid is None:
        stats['games_no_igdb_id'] += 1
    else:
        stats['games_with_igdb_id'] += 1
        all_igdb_refs.add(gid)
        games_igdb_counts[gid] += 1
        if gid in igdb_ids:
            stats['games_igdb_id_found'] += 1
        else:
            stats['games_igdb_id_missing_in_igdb'] += 1
    any_enrichment = False
    for section, fields in enrichment_fields.items():
        obj = doc.get(section)
        present = isinstance(obj, dict) and any(meaningful(obj.get(field)) for field in fields)
        if present:
            stats[f'{section}_with_values'] += 1
            any_enrichment = True
    if any_enrichment:
        stats['games_with_any_enrichment'] += 1
    steam = doc.get('steam')
    if isinstance(steam, dict):
        has_steam = any(meaningful(steam.get(field)) for field in enrichment_fields['steam'])
        if has_steam:
            if steam.get('is_metacritic_fallback') is True:
                stats['steam_values_fallback'] += 1
            else:
                stats['steam_values_not_marked_fallback'] += 1

print('\n'.join(f'{key}={value}' for key, value in sorted(stats.items())))
print(f'games_distinct_igdb_ids={len(all_igdb_refs)}')
print(f'games_igdb_ids_repeated_in_games={sum(n > 1 for n in games_igdb_counts.values())}')
print(f'igdb_ids_unused_by_games={len(igdb_ids - all_igdb_refs)}')
print(f'games_records_per_igdb_id_over_one={sum(n - 1 for n in games_igdb_counts.values() if n > 1)}')
PY

Ran terminal command: python - <<'PY'
import json
from pathlib import Path
root=Path('/home/rosa/Scaricati/igdb_clean-20261130T145225Z-1-001/igdb_clean'); dec=json.JSONDecoder()
def items(path, size=4*1024*1024):
 with path.open(encoding='utf-8') as f:
  b=''; p=0; eof=False; start=False
  while True:
   if p>=len(b) and not eof: b=f.read(size); p=0; eof=not b
   while p<len(b) and b[p].isspace(): p+=1
   if not start:
    if p>=len(b):
     if eof: raise ValueError('empty')
     continue
    if b[p]!='[': raise ValueError('expected array')
    p+=1; start=True
   while True:
    while p<len(b) and (b[p].isspace() or b[p]==','): p+=1
    if p<len(b): break
    if eof: raise ValueError('unterminated')
    tail=b[p:]; b=tail+f.read(size); p=0; eof=len(b)==len(tail)
   if b[p]==']': return
   while True:
    try: obj,end=dec.raw_decode(b,p); break
    except json.JSONDecodeError:
     if eof: raise
     tail=b[p:]; b=tail+f.read(size); p=0; eof=len(b)==len(tail)
   p=end; yield obj
   if p>size: b=b[p:]; p=0
ids={o['id'] for o in items(root/'igdb.json') if o.get('id') is not None}
sections={'hltb':('count_playing','count_backlog','count_comp','count_retired','count_total','comp_main','comp_main_med','comp_plus','comp_plus_med','comp_100','comp_100_med'),'metacritic':('metascore','metascore_count','userscore','userscore_count'),'opencritic':('average_score','reviews_count'),'steam':('peak_ccu','median_playtime_forever','total_positive','total_negative','total_reviews','positive_ratio')}
def yes(x): return x is not None and x is not False and (not isinstance(x,(str,list,dict)) or bool(x))
counts={'matched_total':0,'matched_enriched':0,'unmatched_igdbid_enriched':0,'no_igdbid_enriched':0,'steam_fallback_true':0,'steam_fallback_false':0,'steam_fallback_missing':0}
for o in items(root/'games.json'):
 gid=o.get('igdb_id'); match=gid in ids if gid is not None else False
 if match: counts['matched_total']+=1
 enrichment=any(isinstance(o.get(s),dict) and any(yes(o[s].get(k)) for k in ks) for s,ks in sections.items())
 if enrichment:
  if match: counts['matched_enriched']+=1
  elif gid is None: counts['no_igdbid_enriched']+=1
  else: counts['unmatched_igdbid_enriched']+=1
 steam=o.get('steam')
 if isinstance(steam,dict) and any(yes(steam.get(k)) for k in sections['steam']):
  status=steam.get('is_metacritic_fallback')
  counts['steam_fallback_true' if status is True else 'steam_fallback_false' if status is False else 'steam_fallback_missing']+=1
print(counts)
for a,b in [('matched_enriched', 'matched_total'),('matched_total','total')]:
 if b=='total': denom=770874; num=counts[a]
 else: denom=counts[b]; num=counts[a]
 print(f'{a}_pct={100*num/denom:.2f}')
PY

Ho confrontato i cataloghi locali `games.json` e `igdb.json`, leggendoli in streaming.

**Risultato principale:** su **652.262 schede `games` collegate a un ID IGDB esistente**, **288.986 (44,3%)** hanno anche almeno una metrica aggiuntiva valorizzata fra HLTB, Metacritic, OpenCritic o Steam.

| Metrica presente | Schede |
|---|---:|
| HLTB | 238.983 |
| Steam, con metriche non marcate come fallback | 247.169 |
| Metacritic | 26.512 |
| OpenCritic | 13.432 |

I conteggi delle singole metriche **si sovrappongono**, quindi non vanno sommati.

Altri numeri utili per decidere il merge:

- `games`: **770.874** schede totali; **118.574** senza `igdb_id`.
- `igdb.json`: **386.555** record, con ID univoci.
- **38** schede `games` hanno un `igdb_id` che non trova corrispondenza in IGDB.
- **3.855** record IGDB non sono referenziati da alcun `games.igdb_id`.
- Considerando anche le schede senza un ID IGDB, **407.562** giochi in `games` hanno almeno una metrica aggiuntiva; non tutti, però, sono un arricchimento di un record IGDB abbinato.

Quindi un merge dovrebbe mantenere sia i **3.855 record solo IGDB** sia i giochi arricchiti di `games`, collegando i due lati tramite `igdb_id` solo quando corrisponde.

