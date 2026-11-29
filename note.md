# NinjaDB – games e reviews: scelta di modellazione

Appunti di lavoro sulla relazione tra le collezioni `games` e `reviews`.

## Cosa significa

In `reviews.json` ogni documento è una singola recensione (con `join_key`, `source`, `author`, `score`, `quote`, `date`), quindi la relazione tra `games` e `reviews` è 1-N con N illimitato. Il riassunto per gioco (`hltb`, `metacritic`, `steam`, `opencritic`) sta già dentro `games`.

Due fatti spingono a tenere le recensioni in una collezione a parte:

- **Numero illimitato:** un gioco molto popolare può avere migliaia di recensioni, e un array dentro `games` crescerebbe senza controllo (_Unbounded Array_).
- **Testi pesanti e poco letti:** alcune `quote` superano i 2.000 caratteri, mentre le metriche si leggono spesso.

Mongo carica comunque l'intero documento in memoria, anche con una projection: se i testi stanno dentro `games`, ogni aggregazione di mercato su `games` si trascina dietro testo che non usa. Per questo `reviews` resta separata e `games` tiene solo un sottoinsieme.

## Cosa conviene fare

Un ibrido, il _Subset Pattern_, lo stesso della relazione Gioco–Speedrun:

- **In `games`:** il riassunto numerico e `steam.top_reviews`, un sottoinsieme limitato. Le operazioni sui giochi più apprezzati e sulla divergenza critica/pubblico diventano una lettura su un solo documento.
- **In `reviews`:** tutte le recensioni, collegate al gioco da `join_key`.
- **Indice su `reviews`:** `{ join_key: 1, source: 1, date: -1 }` serve il `$lookup` e l'elenco delle recensioni di un gioco (uguaglianza su gioco e fonte, poi ordinamento per data). Senza indice ogni gioco scandirebbe l'intera collezione.

Il costo è che il riassunto e `top_reviews` duplicano dati di `reviews`. Le recensioni sono dati essenzialmente statici, quindi il rischio di disallineamento è basso: si calcolano una volta nell'ETL. Va detto esplicitamente nella sezione sulla coerenza dei dati duplicati.

## Alternative

- **Embedding totale in `games`:** più semplice e senza `$lookup`, ma l'array di recensioni è illimitato e i testi pesanti finiscono nel documento letto più spesso. Scartato.
- **Collezioni separate senza riassunto in `games`:** ogni lettura sui giochi apprezzati richiede un `$lookup`. Il vantaggio è un confronto misurato (explain e tempi) con l'ibrido, utile per le sezioni su indici e riflessione.

## Da cambiare nella Relazione 3

- **Cardinalità:** 1-N (un gioco ha N recensioni, ognuna è un documento di `reviews`).
- **Scelta:** ibrido (riassunto e `top_reviews` in `games`, tutte le recensioni in `reviews`).
- **Alternativa scartata:** embedding totale, per l'array illimitato e il peso dei testi.
- **Rischio al crescere dei dati:** limitato dal Subset Pattern, perché in `games` entra solo un numero fisso di recensioni; il referencing evita l'array illimitato.

## Da verificare

Quante recensioni ha al massimo un gioco? Il valore va citato nella sezione sul rischio:

```js
db.reviews.aggregate([{ $group: { _id: "$join_key", n: { $sum: 1 } } }, { $sort: { n: -1 } }, { $limit: 1 }])
```

Il campione di `reviews.json` ha tutti punteggi 100: se è così, le medie vanno prese da `games.metacritic.userscore`, non calcolate sulle recensioni.