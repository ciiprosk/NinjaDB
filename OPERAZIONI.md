

| #   | Domanda di mercato                                                                | Cosa fa                                                                            | Campi chiave                                | Tipo / freq. |
| --- | --------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------- | ------------------------------------------- | ------------ |
| N1  | Quali generi/temi rendono meglio, e dove c'è un gap (qualità alta, pochi titoli)? | `$unwind` sui generi, `$group` per genere e periodo di uscita                      | `genres`, `first_release_date`, `metrics.*` | R / M        |
| N2  | Come vanno le piattaforme?                                                        | giochi e score medio per piattaforma; quota di run emulate come segnale del legacy | `platforms`, `system.emulated`              | R / B        |
| N3  | Sviluppatori e saghe: le saghe rendono più dei titoli singoli?                    | `$group` per dev e per `collections`                                               | `involved_companies`, `collections`         | R / B        |
| N4  | Critica vs pubblico: dove divergono? (gemme nascoste)                             | confronto metascore e % positive Steam. È la vostra OP4 evoluta                    | `metrics.*`                                 | R / M-A      |
| N5  | Engagement: dove giocano di più e finiscono il gioco?                             | playtime mediano, completati vs abbandonati per genere                             | HLTB `comp_*`, playtime Steam               | R / B        |
| N6  | Domanda latente (OP5): molti in backlog, poche recensioni                         | filtro + sort su conteggi HLTB                                                     | `count_backlog`, `total_reviews`            | R / B        |
| N7  | Longevità della community (OP2+OP3): giochi con tante run e runner distinti       | `$group` su `speedruns`, poi confronto con score e time to beat                    | `game_id`, `player_id`, `primary_t`         | R / B        |
| N8  | Top speedrun di un gioco per categoria (OP1)                                      | find + sort + limit                                                                | `game_id`, `category`, `primary_t`          | R / A        |
| N9  | Nuova run verificata (OP7)                                                        | insert + aggiornamento top 10                                                      | `speedruns`, `games.top_runs`               | W / M        |


# tabella op con op nostre 

| #   | Vostra OP              | Domanda di mercato                                                                | Cosa fa                                                                            | Campi chiave                                | Tipo / freq. |
| --- | ---------------------- | --------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------- | ------------------------------------------- | ------------ |
| N1  | nessuna (nuova)        | Quali generi/temi rendono meglio, e dove c'è un gap (qualità alta, pochi titoli)? | `$unwind` sui generi, `$group` per genere e periodo di uscita                      | `genres`, `first_release_date`, `metrics.*` | R / M        |
| N2  | nessuna (nuova)        | Come vanno le piattaforme?                                                        | giochi e score medio per piattaforma; quota di run emulate come segnale del legacy | `platforms`, `system.emulated`              | R / B        |
| N3  | nessuna (vicina a OP6) | Sviluppatori e saghe: le saghe rendono più dei titoli singoli?                    | `$group` per dev e per `collections`                                               | `involved_companies`, `collections`         | R / B        |
| N4  | OP4                    | Critica vs pubblico: dove divergono? (gemme nascoste)                             | confronto metascN4ore e % positive Steam. È la vostra OP4 evoluta                  | `metrics.*`                                 | R / M-A      |
| N5  | nessuna (nuova)        | Engagement: dove giocano di più e finiscono il gioco?                             | playtime mediano, completati vs abbandonati per genere                             | HLTB `comp_*`, playtime Steam               | R / B        |
| N6  | OP5                    | Domanda latente: molti in backlog, poche recensioni                               | filtro + sort su conteggi HLTB                                                     | `count_backlog`, `total_reviews`            | R / B        |
| N7  | OP2 + OP3 (in parte)   | Longevità della community: giochi con tante run e runner distinti                 | `$group` su `speedruns`, poi confronto con score e time to beat                    | `game_id`, `player_id`, `primary_t`         | R / B        |
| N8  | OP1                    | Top speedrun di un gioco per categoria                                            | find + sort + limit                                                                | `game_id`, `category`, `primary_t`          | R / A        |
| N9  | OP7                    | Nuova run verificata                                                              | insert + aggiornamento top 10                                                      | `speedruns`, `games.top_runs`               | W / M        |
|     |                        |                                                                                   |                                                                                    |                                             |              |
|     |                        |                                                                                   |                                                                                    |                                             |              |

Due note sulla corrispondenza:

- **OP6 (personaggi in più giochi)** non ha una controparte: la più vicina è N3, che però parla di sviluppatori e saghe, non di personaggi.
- **N7 copre OP2 e OP3 solo in parte.** OP2 confronta le run con il time to beat e OP3 cerca i runner più attivi, mentre N7 le unisce in una sola analisi per gioco. Se preferite tenerle separate, N7 si può spezzare in due.

Le righe senza OP vostra (N1, N2, N3, N5) sono le aggiunte: se non le volete, il vostro workload resta di sette operazioni.

Qualche nota onesta:

- **OP6 (personaggi) c'entra poco col mercato.** Si recupera meglio con N3 (saghe), che è una vera domanda di business. Se ci tenete alle N:M, potete tenere entrambe.
- **Quasi tutte sono aggregazioni che scandiscono molti documenti**, quindi gli indici aiutano poco lì. Per mostrare un beneficio vero vi servono operazioni selettive. Ottime sono N8 e N9, e potete rendere selettive anche N1/N4 con un `$match` iniziale, per esempio `first_release_date >= 2015` o una piattaforma. Così avete pure la risposta alla domanda della sezione 6 sull'ordine degli stage (`$match` prima di `$unwind` e `$group`).
- **Non esagerate.** Ogni operazione in più significa una pipeline, un explain e una giustificazione da difendere all'orale. Direi 8-10 in tutto.
- **Attenzione alla coerenza coi dati.** N5 usa `count_comp` e `count_retired`, che nelle vostre decisioni sono ancora "forse". N4 sulle testate (autore/publication) è limitata dal tetto di 5 recensioni per gioco

# op finali forse 
Ok, allora il workload diventa di sei operazioni. Sul tuo dubbio: sì, N9 è proprio l'operazione CRUD del gruppo, cioè l'unica scrittura. Sta nel workload perché vi serve per parlare del costo degli indici sulle scritture e della coerenza dei dati duplicati (`top_runs`).

|ID|Da|Operazione|Tipo|Freq.|Filtro / ordinamento|
|:-:|:-:|:--|:-:|:-:|:--|
|OP1|N8|Migliori speedrun di un gioco, per categoria|R|A|`game_id`, `category`; sort `primary_t` crescente, limit 10|
|OP2|N4|Giochi più apprezzati e divergenza critica/pubblico|R|A|soglia su `metascore_count` e `userscore_count`; sort per metascore o per la differenza|
|OP3|N7|Longevità della community: run e runner distinti per gioco, confrontati con score e time to beat|R|B|`$group` per `game_id`, poi join con `games`|
|OP4|N6|Giochi di nicchia di qualità|R|B|`hltb.count_backlog` alto, `userscore_count` basso, `metascore` sopra soglia|
|OP5|N3|Sviluppatori e saghe|R|B|`$unwind` su `developers`, `$group` su `collections`, minimo N giochi|
|OP6|N9|Inserimento di una nuova run verificata e aggiornamento della top 10|W|M|`game_id`, `category`, `primary_t`|

Ecco come definirei meglio le operazioni che hanno bisogno di precisione.

**OP4 (N6, giochi di nicchia).** "Nicchia" va reso misurabile: giochi con molti utenti che li hanno messi in backlog (`hltb.count_backlog`), pochi voti utente (`metacritic.userscore_count`) e qualità alta (`metascore` ≥ 75). Una pipeline possibile: `$match` con le tre soglie, `$addFields` con il rapporto backlog/voti (attenzione alla divisione per zero), `$sort` decrescente, `$limit` 20. Le soglie vanno fissate sui percentili reali. Prima controllate la copertura: quanti giochi hanno questi campi non nulli. Non usate `steam.total_reviews`, che nei campioni è quasi sempre `null`.

**OP5 (N3, sviluppatori e saghe).** Il dataset non ha dati di vendita, quindi "rendono di più" va letto come qualità media (e magari engagement, `hltb.count_total`). Va scritto nella relazione, altrimenti l'orale ve lo chiede. Tre confronti possibili: media di metascore per collezione (almeno 3 giochi), per sviluppatore (almeno 5 giochi), e giochi in una saga contro giochi senza saga.

**OP2 (N4).** Verificate la scala di `userscore`: nel campione è 91.0, quindi sembra 0-100 come `metascore`, ma conferma prima di sottrarre.

**OP3 (N7).** Raggruppate prima le run per gioco e fate il `$lookup` verso `games` dopo: così i join sono pochi invece di uno per run. È anche la risposta pronta alla domanda della sezione 6 sull'ordine degli stage.

**OP6 (N9).** Copre Create (insert della run) e Update (`$push` con `$sort` e `$slice` su `top_runs`). Se volete che la sezione CRUD abbia anche un Delete (per esempio una run ritirata, con ricalcolo della top 10), non è nel workload: chiedete alla prof se serve che ogni lettera CRUD abbia un'operazione.

Un prezzo da conoscere: scartando N1 (generi per periodo) perdete l'esempio più pulito di `$match` iniziale con indice. Gli indici forti restano OP1 e OP2, OP3 può diventare una query "covered" su `speedruns`, OP4 un caso da misurare e OP5 un buon candidato a "indice scartato", perché scandisce quasi tutto.

Se la tabella ti torna, il prossimo passo è fissare le soglie e controllare la copertura dei campi dopo aver lanciato lo script sui dati veri.

## CRUD su tutte le collezioni?

Non so se la prof lo pretenda, quindi chiedetelo insieme all'altra domanda sulle relazioni. Il template però non lo chiede esplicitamente: la tabella collega ogni operazione CRUD a una OP. Un criterio ragionevole è che ogni collezione abbia almeno un insert (anche l'import) e le letture che servono alle OP, mentre update e delete ci sono solo dove il workload li giustifica.

Per voi, a occhio:

- **`speedruns`:** insert (OP7), letture (N7, N8) e magari una delete o correzione se una run viene ritirata.
- **`games`:** insert dell'import e update di `top_runs` quando arriva una nuova run.

Un trucco utile per OP7: una singola update tiene la top 10 sempre ordinata e limitata:

```js
db.games.updateOne({ _id: gameId },
  { $push: { "top_runs.<categoria>": { $each: [run], $sort: { primary_t: 1 }, $slice: 10 } } })
```

La run che esce dalla top 10 resta in `speedruns`, che fa da storico. Ma insert e update toccano due collezioni, quindi non sono atomici a meno di usare una transazione. È proprio la vostra sezione "coerenza dei dati duplicati": o usate una transazione, oppure fate prima l'insert e poi l'update, con l'update rieseguibile senza danni.

Se per te va bene, il prossimo passo è scegliere quali di queste tenere (io taglierei N2 e N6 per primi) e scrivere filtro, ordinamento e indice per le prime tre.