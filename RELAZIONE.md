––
# Relazione – [NinjaDB]
Componenti: [Rosa Passaro, IE22700227 - Omar Silano, IE22700120 - Antonio Vitale, IE22700259]

## Dominio e applicazione (max 150 parole)

Nota: nel database Speedrun, solo le speedrun che sono verificate da speedrun.com

## 1. Operazioni e workload
| ID  | Operazione                                                                                      | Tipo (R/W) | Frequenza stimata (A/M/B) | Campi di filtro/ordinamento                                                                                             | Motivazione della stima (1-2 righe)                                                                                                                       |
| :-: | :---------------------------------------------------------------------------------------------- | :--------: | :-----------------------: | :---------------------------------------------------------------------------------------------------------------------- | :-------------------------------------------------------------------------------------------------------------------------------------------------------- |
| OP1 | Recuperare le 10 speedrun più veloci per uno specifico gioco e una specifica categoria          |     R      |             A             | Filtro: `game_join_key`, `category_id`. Ordinamento: `primary_time_s` crescente. Limite: 10                             | È una funzionalità centrale della pagina di un gioco, consultata frequentemente dagli utenti per visualizzare le migliori prestazioni.                    |
| OP2 | Classificare i giochi in base agli score e individuare divergenze tra critica e utenti          |     R      |             A             | `metacritic.metascore`, `steam.total_positive`, `steam.total_reviews`; ordinamento per divergenza calcolata             | Permette di individuare giochi con valutazioni discordanti, escludendo quelli con un numero insufficiente di voti per rendere il confronto significativo. |
| OP3 | Calcolare l'attività speedrun per gioco e categoria, confrontandola con le metriche del gioco   |     R      |            B/M            | Filtro: `game_join_key`, `category_id`, `player_id`. Raggruppamento e conteggio run e runner distinti; join con `games` | È un'analisi aggregata che richiede l'elaborazione dello storico delle run e l'integrazione con le metriche del catalogo.                                 |
| OP4 | Individuare giochi con backlog elevato, buona valutazione critica e poche recensioni OpenCritic |     R      |             B             | `hltb.count_backlog`, `metacritic.metascore`, `opencritic.reviews_count`; ordinamento per backlog decrescente           | È un'analisi esplorativa, utilizzata per individuare giochi potenzialmente interessanti ma relativamente poco recensiti.                                  |
| OP5 | Confrontare qualità ed engagement per sviluppatore o saga                                       |     R      |             B             | `developers` o `collections`; raggruppamento, conteggio giochi e score medi; ordinamento per score medio                | È un'analisi comparativa sul catalogo, che richiede aggregazioni su più giochi e viene presumibilmente eseguita meno frequentemente.                      |
| OP6 | Inserire una nuova speedrun e aggiornare la Top 10 della relativa categoria                     |     W      |             M             | Identificativo univoco della run; `game_join_key`, `category_id`, `primary_time_s`                                      | L'inserimento deve evitare duplicazioni e mantenere aggiornata la leaderboard, ordinata per tempo e limitata a dieci risultati.                           |


## 2. Modellazione (max 120 parole per relazione)

(((
NOTA: we raga sono Omar questa è una nota da eliminare quando consegnamo, praticamente dobbiamo trovare le relazioni principali del nostro modello, e poi dobbiamo scegliere un pattern da applicare tra questi 3:
1. embedding -> inserisci i dati collegati dentro lo stesso documento JSON. Velocizza le query, fai le READ direttamente senza join. Tuttavia abbiamo un vincolo di documenti max. 16 MB su MongoDB, quindi per le relazioni che prevedono unione di troppi dati bisogna fare attenzione
2. referencing -> i documenti in relazione sono separati, ma hanno una chiave esterna che li collega. Quindi, qui risparmi memoria per i singoli documenti, ma devi fare le Join quindi le query sono più lente
3. ibrido -> bellissimoooooo. Fai un po' embedding e un po' referencing, qua sembra la cache perché i dati che più ti interessano li embeddi (quindi quelli che usi di più nelle operazioni), e gli altri fai referencing (quelli che usi di meno, ad esempio le speedrun ormai obsolete diventano dati più rari)L'inserimento deve evitare duplicazioni e mantenere aggiornata la leaderboard, ordinata per tempo e limitata a dieci risultati.
)))

## Relazione 1: Gioco–Speedrun

**Cardinalità:** 1:N. Un gioco può avere molte speedrun; ogni run è associata a un solo gioco, dopo una mappatura verificata.

**Scelta:** Modello ibrido. Tutte le run restano nella collezione `speedrun`; la collezione `leaderboards` — da realizzare — conterrà al massimo le prime 10 per gioco e categoria.

**Alternativa scartata:** Incorporare tutte le run nel documento del gioco, perché l’array crescerebbe senza limiti.

**Operazioni:** OP1, OP3, OP6.  
**Rischio:** La top 10 va aggiornata quando cambiano le run; lo storico in `speedrun` resta la fonte autorevole.

**Esempio:** `leaderboards` contiene `game_join_key`, `category_id` e `top_runs` (massimo 10 elementi).

## Relazione 2: Gioco–Metriche aggregate

**Cardinalità:** 1:0..1 per fonte. Ogni gioco può avere metriche Metacritic, OpenCritic, Steam o HLTB, che possono anche mancare.

**Scelta:** Embedding. Le metriche sono incorporate nel documento del gioco e, nel catalogo arricchito, si trovano in `merged_games.game`. Non serve una collezione separata per le metriche.

**Alternativa scartata:** Conservare le metriche in una collezione separata, perché vengono lette insieme ai dati del gioco.

**Operazioni:** OP2, OP3, OP4, OP5.  
**Rischio:** Basso; sono sotto-documenti di dimensione limitata. Le scale dei punteggi restano distinte per fonte.

**Esempio:** `game.metacritic`, `game.opencritic`, `game.steam`, `game.hltb`.

## Relazione 3: Gioco–Recensioni

**Cardinalità:** 1:N. Un gioco può avere molte recensioni; ogni recensione è associata a un gioco.

**Scelta:** Modello ibrido. Il corpus completo resta nella collezione `recensioni`; in `merged_games.review_samples` si incorpora un campione di massimo 12 recensioni per gioco: 6 OpenCritic (2 per fascia: 0–59, 60–79, 80–100) e 6 Steam (3 positive e 3 negative). Si selezionano solo recensioni con testo.

**Alternativa scartata:** Incorporare tutte le recensioni nel catalogo, perché i testi sono numerosi e farebbero crescere troppo i documenti.

**Operazioni:** OP2; il campione offre esempi qualitativi, mentre il confronto usa le metriche aggregate.  
**Rischio:** Il campione è limitato e rigenerabile dal corpus completo; non è una misura rappresentativa dell’utenza né garantisce recensioni in inglese.

**Esempio:** `review_samples.opencritic_critics[]` e `review_samples.steam_users[]`.
-------------------------------------------
scelte di rosy:
forse ha seno definire 
Giocatore–Speedrun: 1:N; una run ha un player_id, mentre un giocatore può avere più run. È utile per OP3, che conta i runner distinti. Al momento è un riferimento logico dentro speedrun, non una relazione con una collezione players.

questa non mi ha convitno vedete voi 
Gioco–Sviluppatore/Collezione: N:M, rappresentata dagli array in games. È rilevante per OP5, che confronta giochi per sviluppatore o saga/collezione. Non serve introdurre collezioni developers o collections se vi bastano i valori attuali.
---


## 3. Validazione (max 100 parole)
Per ogni collezione, spiegare i vincoli imposti nel validatore e il motivo di ciascuno, ad esempio, quale errore nei dati previene. Indicare anche un vincolo che si è deciso di non imporre, e perché.
Esempio di inserimento rifiutato: [file] → [regola violata] → [messaggio d'errore]
Vincolo NON imposto e motivo:


## 4. CRUD (max 80 parole)
| Operazione | File | OP di riferimento (sezione 1) |
|------------|------|-------------------|
Coerenza dei dati duplicati:



## 5. Indici (max 100 parole per indice)
| Indice | OP servite | Stage prima → dopo | docsExamined prima → dopo | keysExamined | nReturned | ms prima → dopo | File explain |
|--------|------------|--------------------|---------------------------|--------------|-----------|-----------------|--------------|

Indici composti – ordine dei campi (se ESR):
Indice scartato (e perchè):


## 6. Query e aggregation
Per ogni pipeline: | Stage | Ruolo (1 riga) |
L'ordine degli stage influisce sulle prestazioni? (1 riga)


## 7. Riflessione critica e uso dell'AI (max 250 parole)
Parti in cui è stata usata l'AI:
Un suggerimento rifiutato e perché:
La decisione di cui siamo meno convinti:
