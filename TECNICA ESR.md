La tecnica per la reazioe dell'indice è:
- **EQUALITY**: query che dveono fare match su un singolo valore. Un'uguaglianza esatta permete a mongodb di saltare al punto esatto dell'albero Btree dell'nidce senza scansione di cahivi iinutili.
>[!example]
>se cerchi `source: "steam"` e `date >= 2024-01-01`, l'indice deve essere `{ source: 1, date: 1 }`. Se mettessi `date` prima di `source`, MongoDB dovrebbe controllare tutte le date dal 2024 in poi e scartare a mano quelle che non sono `"steam"`, leggendo molte più chiavi dell'indice.
```
	db.movies.find(
		{title:"The Hobbit"},
		{title:1, year:1}
	)
	
	oppure
	
	db.moviews.find(
		{title: {$eq: "The Hobbit"}},
		{title:1, year:1}
	)
```
Se in un aquery ho un'uguaglinza esatta su più campi, si possono mettere nell'ridne che si vuole **purhcé siano entrambi** prima dei campi di orginameto (`sort`) e di intervallo (`range`).
La selettività indica quanto un filtro roesce e streingere i risultati eliminando subito la maggior parte dei docuemenyi.

-  **SORT:**  Quando a MongoDB viene richiesto un ordinamento (`.sort()`) ma non esiste un indice già ordinato nel modo giusto per soddisfare la richiesta, il database esegue un _sort in-memory_. Senza un indice adatto, MongoDB legge tutti i documenti che soddisfano il filtro in ordine sparso, li carica in RAM in un buffer dedicato (con un limite massimo predefinito di 100 MB) e li ordina tutti in blocco prima di poter restituire i risultati. Con un indice adatto, invece, le chiavi sono già salvate su disco in ordine crescente o decrescente: MongoDB legge i documenti già ordinati e, in presenza di un `.limit()`, si ferma subito senza dover esaminare o ordinare il resto della collezione.
```
	db.movies.find(    
		{ directors: "David Lynch" },    
		{ title: 1, year: 1 } )
	.sort( { year: 1 } )
```
- **RANGE**: Riguarda gli operatori di intervallo come `$gte`, `$gt`, `$lte`, `$lt`, `$ne` oppure `$in` su più valori. A differenza dell'uguaglianza esatta, questi operatori non puntano a un singolo valore preciso, ma chiedono a MongoDB di scorrere un intero intervallo di chiavi nell'indice. Poiché un filtro _range_ apre una scansione su molti valori diversi, interrompe l'ordinamento dei campi successivi nell'indice: se venisse messo prima del campo _Sort_, MongoDB non troverebbe più i risultati già ordinati e dovrebbe riordinarli in RAM. Mettendolo per ultimo (`E -> S -> R`), invece, MongoDB filtra prima per uguaglianza, sfrutta l'ordinamento dell'indice e solo alla fine scarta i documenti fuori intervallo.
```
db.movies.find(    
	{ runtime: { $gte: 1000 } },    
	{ title: 1, runtime: 1, year: 1, plot: 1 } 
)
```


>[!**Trade-off della regola ESR:**]
> 
> - **Regola standard (`E -> S -> R`):** Conviene quando il filtro di intervallo (_Range_) non è molto selettivo e la query ha un `.limit()` piccolo. In questo caso MongoDB scorre l'indice già ordinato per _Sort_, verifica mano a mano le condizioni di intervallo e si ferma appena trova i primi $N$ risultati (es. 15), evitando completamente il _sort in-memory_.
>     
> - **Eccezione (`E -> R -> S`):** Conviene quando il filtro _Range_ è molto selettivo ed elimina la stragrande maggioranza dei documenti. I pochi documenti superstiti possono essere ordinati direttamente in RAM in tempi trascurabili, risultando molto più veloce rispetto allo scorrere l'intero indice ordinato per _Sort_ scartando milioni di chiavi fuori intervallo.

**Considerazioni**
- Inequality operators such as [`$ne`](https://www.mongodb.com/docs/manual/reference/operator/query/ne/#mongodb-query-op.-ne) or [`$nin`](https://www.mongodb.com/docs/manual/reference/operator/query/nin/#mongodb-query-op.-nin) are range operators, not equality operators.
- [`$regex`](https://www.mongodb.com/docs/manual/reference/operator/query/regex/#mongodb-query-op.-regex) is a range operator.
- [`$in`:](https://www.mongodb.com/docs/manual/reference/operator/query/in/#mongodb-query-op.-in)
    - When `$in` is used alone, it is an equality operator that performs a series of equality matches.
    - When `$in` is used with `.sort()`:
        - If `$in` has fewer than 201 array elements, the elements are expanded and then merged in the sort order specified for the index using a `SORT_MERGE` stage. This improves performance for small arrays. In this case, `$in` is similar to an equality predicate with ESR.
            
        - If `$in` has 201 elements or more, the elements are ordered like a range operator. In this case, the performance improvement for small arrays isn't realized. It isn't possible for the subsequent fields in the index to be used for sorting, and `$in` is similar to a range predicate with ESR.
            
        - If you typically use `$in` operators with small arrays, include them earlier in the index specification. If you typically use large arrays, include `$in` operators where you would include a range predicate.

### Operazioni find()
Ritorn ovviamente documenti da MOngoDB, con filtri, projection sui campi e options query per persnalizzare il sisultato.

```
db.collection.find( <query>, <projection>, <options> )
```
- query è optional, specifica il filtro di selezione usano un operatore può essere inserito vuoto `{}` o `{query}`, per ritornare tutti i doceumnti bisgna omettere quetso parametro.
- porjection è optionale, specifica i campi da ritornae nei doucemtni ceh matchiano il filtro, per fornare tutti i campi bisgna ometterlo.
- options è opzionale, specifica opzioni addizionali per la query, quets opzioni cambiano il comportamento della query e come sono ritornati i risutlati.
### `Query`

```
{field: { $operator. "Thing" }}
```
La sintasssi base delle query è formata da 7 categoriedi operatori:
1. **confronto:** confrontano valori numerici, stringhe o date `$eq, $gt/$gte, $lt/$lte, $in.
2. **logici:** combinano più condizioni insieme come `$and, $or, $not, $nor`.
3. **array**: lavorano su campi che contenogno liste `$all, $size, $elemMatch`
4. **data type**: controllano la struttura del docuemento `$exists`.
5. **geospaziali**: servono per calocli su mappe, coordinate GPS e distanze sulla superficie terrestre  `$near, $geiWithin`
6. **bitwise** Controllano i singoli bit di valori numerici o binari (usati spesso per flag o permessi), ``$bitsAllSet, $bitsAnyClear.
7. **miscellaneous** peratori speciali per esigenze particolari, `$regex` (ricerca tramite espressioni regolari nel testo), `$expr` (permette di confrontare due campi dello stesso documento tra loro), `$mod` (operazioni di modulo/resto matematico), `$where` (esegue codice JavaScript per filtrare, sconsigliato se non necessario perché lento).

### `Options`

| Opzione                   | Descrizione                                                                                                                        |
| :------------------------ | :--------------------------------------------------------------------------------------------------------------------------------- |
| **`allowDiskUse`**        | Consente di scrivere file temporanei su disco se l'operazione supera i 100 MB di memoria RAM.                                      |
| **`allowPartialResults`** | Su cluster sharded, permette di restituire risultati parziali anziché un errore se uno o più shard non sono disponibili.           |
| **`awaitData`**           | Mantiene il cursore in attesa di nuovi dati quando il flusso si esaurisce (richiede `tailable: true`).                             |
| **`collation`**           | Imposta le regole specifiche della lingua per il confronto delle stringhe (es. maiuscole/minuscole, accenti).                      |
| **`comment`**             | Aggiunge un commento (`$comment`) alla query, utile per identificarla nei log del profiler.                                        |
| **`explain`**             | Restituisce le statistiche di esecuzione e il piano della query in base al livello di dettaglio indicato (es. `"executionStats"`). |
| **`hint`**                | Forza l'ottimizzatore a utilizzare uno specifico indice per eseguire la query.                                                     |
| **`limit`**               | Limita il numero massimo di documenti restituiti nel set di risultati.                                                             |
| **`max`**                 | Imposta il limite superiore esclusivo per uno specifico indice.                                                                    |
| **`maxAwaitTimeMS`**      | Tempo massimo (in millisecondi) di attesa del server per nuovi documenti su un cursore tailable (`tailable` e `awaitData` attivi). |
| **`maxTimeMS`**           | Tempo massimo (in millisecondi) concesso al server per completare l'esecuzione della query.                                        |
| **`min`**                 | Imposta il limite inferiore inclusivo per uno specifico indice.                                                                    |
| **`noCursorTimeout`**     | Impedisce al server di chiudere automaticamente il cursore dopo il timeout standard di inattività (10 minuti).                     |
| **`projection`**          | Specifica quali campi includere o escludere nei risultati (ha la precedenza il secondo parametro di `find()` se passati entrambi). |
| **`readConcern`**         | Definisce il livello di coerenza dei dati letti (es. `"local"`, `"majority"`).                                                     |
| **`readPreference`**      | Specifica da quali nodi del replica set leggere i dati (es. `"primary"`, `"secondary"`).                                           |
| **`returnKey`**           | Se impostato su `true`, restituisce solo le chiavi dell'indice utilizzato anziché l'intero documento.                              |
| **`showRecordId`**        | Aggiunge il campo `$recordId` a ogni documento restituito per indicarne la posizione nel set di risultati.                         |
| **`skip`**                | Indica quanti documenti saltare prima di iniziare a restituire i risultati.                                                        |
| **`sort`**                | Definisce l'ordine dei documenti restituiti (`1` crescente, `-1` decrescente).                                                     |
| **`tailable`**            | Mantiene aperto il cursore anche dopo aver letto tutti i risultati iniziali (valido solo su *Capped Collections*).                 |
### `projection`

| Sintassi / Operazione                | Esempio                                                         | Descrizione                                                                                                                  |
| :----------------------------------- | :-------------------------------------------------------------- | :--------------------------------------------------------------------------------------------------------------------------- |
| **`<campo>: 1` / `true`**            | `{ name: 1, birth: 1 }`                                         | Include esplicitamente i campi specificati (il campo `_id` resta incluso di default).                                        |
| **`<campo>: 0` / `false`**           | `{ birth: 0, death: 0 }`                                        | Esclude i campi specificati e restituisce tutti gli altri.                                                                   |
| **`_id: 0`**                         | `{ name: 1, _id: 0 }`                                           | Sopprime il campo `_id` (unica esclusione ammessa quando si usano inclusioni `1`).                                           |
| **`"<campo>.<sottocampo>": 1`**      | `{ "name.last": 1 }`                                            | Include un campo annidato utilizzando la *dot notation*.                                                                     |
| **`<campo>: { <sottocampo>: 1 }`**   | `{ name: { last: 1 } }`                                         | Include un campo annidato utilizzando la forma a documento nidificato.                                                       |
| **`"<array>.$": 1`**                 | `{ "awards.$": 1 }`                                             | Restituisce solo il primo elemento dell'array che soddisfa la condizione della query (non valido sulle viste).               |
| **`<array>: { $elemMatch: {...} }`** | `{ awards: { $elemMatch: { year: 1980 } } }`                    | Restituisce solo il primo elemento dell'array che corrisponde ai criteri di `$elemMatch` (non valido sulle viste).           |
| **`<array>: { $slice: n }`**         | `{ contribs: { $slice: 2 } }`                                   | Limita il numero di elementi restituiti da un array (es. primi `2`, ultimi `-2`, o `[skip, limit]`).                         |
| **`<campo>: { $meta: <tipo> }`**     | `{ score: { $meta: "textScore" } }`                             | Include metadati generati dalla query (es. punteggio di ricerca testuale) (non valido sulle viste).                          |
| **`<campo>: <espressione>`**         | `{ fullName: { $concat: ["$name.first", " ", "$name.last"] } }` | Crea un nuovo campo calcolato o sovrascrive un campo esistente usando operatori di aggregazione.                             |
| **`<campo>: <valore letterale>`**    | `{ status: "Active" }`                                          | Proietta un nuovo campo con un valore stringa o array statico.                                                               |
| **`<campo>: { $literal: <val> }`**   | `{ code: { $literal: 1 } }`                                     | Proietta un valore letterale numerico (`0`, `1`) o booleano senza che venga interpretato come flag di inclusione/esclusione. |

---
## OPERAZIONE 2
1. `db.games.distinct("igdb.genres")` 
	res: `"game.genres": { $in: ["Role-playing (RPG)", "Adventure", "Platform", "Indie"] }` scekti perché più fiorenti.
2. recuperare recensioni d'elite critica (>= 90)
3. recuperare recensioni negative di giocatori con lameno 50 ore di gioco (veterani) è come se fosse giocatori veri e non bot.
	> Un critico professionista gioca spesso un titolo per 15-30 ore prima della data di uscita per scrivere la recensione e dargli $\ge 90$. Un giocatore con $\ge 50$ ore ha passato molto più tempo sul gioco del recensore stesso: mettere a confronto queste due prospettive fa emergere esattamente il divario tra **l'impressione a caldo della critica** e **la tenuta nel lungo periodo per i giocatori**.

Per OP2 staimo lavoarano sulla find, quindi non dobbiam far e join che spetta alla op4.
quindi lavoriamo solo su una delle due collezioni, piché ci serve conoscere le singole recensioni, lavoriamo SOLO su reviews.
- da  reviews prendiamo i generi scelti (non sul numero di recensioni perché ho preso solo un sottoinsieme di recensioni).
		`find({game.genres: {$in [ generi scelti da me] } },{},{})`
- dalle recensioni risultatni dobbiamo prendere le reviews dei critic con socre >= 90 `score.normalized_100` `source_type: "critic"`.

```javascript
db.reviews.find(
	{
		"game.game_type": {$eq: "Mainstream"},
		"game.genres": {$in : ["Role-playing (RPG)", "Adventure", "Platform", "Shooter"]},
		"date": { $type: "date" },
		"playtime_forever_hours": {$gte : 50},
		$or : [
			{ //CRITICA ENTUSIASTA >= 90
				"source_type": "critic",
				"score.normalized_100": {$gte: 90},
				"publication_name" : {$nin: [null, ""] },
				"text": {$nin: [null, ""]}
			},
			{ //CRITICA NON MOLTO ENTUSIASTA <= 50 
				"source_type": "critic",
				"score.normalized_100": {$lte: 50},
				"publication_name" : {$nin: [null, ""] } ,
				"text": {$nin: [null, ""]}
			},
			{ //utenti non troppo felici e veterani (ore d gioco 50 e passa ore)
			// è imprtante notare ceh 50 ore per gli utenti delusi per un gicoo di genere ad esempio rpg è abbastzna a isolare un campioe signfiicativo
				"source":"steam",
				"source_type": "user",
				"voted_up": false,
				"text": {$nin: [null, ""]}
			},
			{ //steam felice con ore 100 (giocatore davvero soddisfatto)
				"source": "steam",
				"source_type": "user",
				"voted_up": true,
				"playtime_forever_hours": {$gte: 100},
				"text": {$nin: [null, ""]}
			},
			{
				"source": "metacritic",
				"source_type": "user",
				"score.normalized_100": {$lte: 40},
				"text": {$nin: [null, ""]}
			}
		],//or terminato 
		  
	},// parentesi query terminata
	{ //PORJECTION: voglio il gicoo e il gener SICURO
		"game.join_key":1,
		"game.genres": 1,
		"source": 1,
		"source_type": 1,
		"score.normalized_100": 1,
		"voted_up": 1,
		"date":1,
		"author": 1,
		"publication_name":1,
		"text":1		
	},
	{ // options finali, ordiniamo per data e limitiamo i siultati 
		sort : {date: -1 }, //sorting desceding dal piu recente
		limit: 30
	}
).explain("allPlansExecution")
```

sort: `{ $sort: { <field1>: <sort order>, <field2>: <sort order> ... } }`
indice composto: `db.reviews.createIndex({"game.game_type":1, "date": -1, "game.genres":1},{name: "index_op2_ESR"})`

| **Metrica (executionStats)**                    | **Prima (Senza Indice)**                                                                          | **Dopo (index_op2_ESR)**                       | **Miglioramento**               |                  |                  |                |                  |
| ----------------------------------------------- | ------------------------------------------------------------------------------------------------- | ---------------------------------------------- | ------------------------------- | ---------------- | ---------------- | -------------- | ---------------- |
| **Piano vincente (`winningPlan`)**              | `COLLSCAN` → `SORT` → `PROJECTION`                                                                | `IXSCAN` → `FETCH` → `PROJECTION` → `LIMIT`    | **Eliminato `SORT` in memoria** |                  |                  |                |                  |
| **Tempo di esecuzione (`executionTimeMillis`)** | **6.161 ms** (~6,16 s)                                                                            | **8 ms**                                       | **-99,87% (~770x più veloce)**  |                  |                  |                |                  |
| **Documenti esaminati (`totalDocsExamined`)**   | **3.502.237** (100% della collezione)                                                             | **310**                                        | **-99,99% (11.297x meno docs)** |                  |                  |                |                  |
| **Chiavi d'indice lette (`totalKeysExamined`)** | **0**                                                                                             | **785**                                        | Scansione B-Tree mirata         |                  |                  |                |                  |
| **Documenti restituiti (`nReturned`)**          | **30**                                                                                            | **30**                                         | Identico                        |                  |                  |                |                  |
| **Stato / Piano**                               | **Chiavi / Ordine**                                                                               | **Stage principale**                           | **Score**                       | **keysExamined** | **docsExamined** | **nReturned**  | **Tempo**        |
| **BEFORE** (indici nascosti)                    | Nessun indice OP2                                                                                 | `COLLSCAN` + `SORT` (`17.403` B)               | —                               | `0`              | `3.502.237`      | `30`           | `6.183 ms`       |
| **AFTER — Winning Plan**                        | `index_op2_ESR_genres` (`game.game_type: 1, game.genres: 1, date: -1, playtime_forever_hours: 1`) | `SORT_MERGE` (`4x IXSCAN`) + `FETCH` + `LIMIT` | **`2.0802`**                    | **`334`**        | **`41`**         | **`30`**       | **`13 ms`**      |
| **AFTER — Rejected #1**                         | `index_op2_ESR_base` (`game.game_type: 1, date: -1, playtime_forever_hours: 1`)                   | `IXSCAN` + `FETCH` + `LIMIT`                   | `1.0669`                        | `375`            | `76`             | `25` _(trial)_ | `0 ms` _(stima)_ |
| **AFTER — Rejected #2**                         | `index_op2_non_ESR` (`game.game_type: 1, playtime_forever_hours: 1, date: -1`)                    | `IXSCAN` + `FETCH` + `SORT`                    | `1.0001`                        | `375`            | `375`            | `0` _(trial)_  | `9 ms` _(stima)_ |


| **Valore $in su game.genres**   | **keysExamined** | **seeks** | **nReturned (branch)**                                          |
| ------------------------------- | ---------------- | --------- | --------------------------------------------------------------- |
| `"Adventure"`                   | `151`            | `131`     | `21`                                                            |
| `"Platform"`                    | `48`             | `42`      | `7`                                                             |
| `"Role-playing (RPG)"`          | `72`             | `50`      | `23`                                                            |
| `"Shooter"`                     | `63`             | `49`      | `15`                                                            |
| **Totale fuso da `SORT_MERGE`** | **`334`**        | **`272`** | **`41` doc al `FETCH`** (`66` testati, `22` duplicati scartati) |
### Lettura di STATS

Il metodo `.explain("<verbosity>")` in MongoDB non esegue solo una diagnosi: ti apre il cofano del motore di esecuzione per farti vedere **come** MongoDB sceglie la strategia migliore per la tua query e **quanto costa** in termini di tempo, documenti letti e memoria.

Esistono **tre livelli crescenti di dettaglio (verbosity)**, ciascuno dei quali include tutto il livello precedente più nuove informazioni.
1. `query planner`
	modalità di default. Non esgue davvero la query ma si limita a chiamare il Query Optimizer per decidere quale piano usare.
	Valuta gli indiici disponibili sulla collezione, genera i piani candidai e sceglie il piano vincenet: `winningPlan`, scartando gli altri `rejectedPlans`.
	- `winningPlan.stage`: dice subito se la query è veloce o lenta
		- `COLLSCAN` scansione completa della collezione;
		- `IXSCAN` scansione su un indice;
		- `FETCH` recuepro dei docuemtni completi dell collezione a partire dai putatori trovati durante `IXSCAN`;
		- `SORT` oridnameneto in memoria, ha un lmite di 100MB in RAM.
2. `ecexutionStats`
	include tutto l'output fi queryPlanner, ma esegue davvero il piano vincente raccogliendo lemertriche reali di csoto, ma non esegue i piani scartati.
	- `nReturned` numero di docuemnti effettivamente resistuiti dall query;
	- `totalKeyExamined` umero di chiavi di indice lette;
	- `totalDocsExamined`  numero di docuemnti letti;
	- `executionTimeMillis` tempo totale di esecuzione della query in millisecondi
	- **rapporto ideale** `nReturned` : `totalKeysExamined` : `totalDocsExamined`, dovrebbe avvicinarsi a **1 : 1 : 1** (oppure `totalDocsExamined: 0` nelle _covered query_). Se `totalDocsExamined` è molto più alto di `nReturned`, manca un indice o quello usato è poco selettivo.
3. `allPlanExecution`
	È il livello massimo di dettaglio: include `queryPlanner` ed `executionStats`, aggiungendo le statistiche delle esecuzioni parziali (`allPlansExecution`) di **tutti i piani candidati** — sia il `winningPlan` sia i `rejectedPlans` — testati durante la fase di valutazione iniziale del Query Optimizer.
	Serve a capire **perché** MongoDB ha preferito un indice rispetto a un altro quando esistono più indici compatibili con la query (confrontando i `works`, le chiavi e i documenti letti da ogni piano durante il test).