Esattamente! Hai capito il concetto fondamentale. Quando trasformi MongoDB in Neo4j, devi decidere **quali informazioni diventano proprietà dei nodi e quali diventano nodi collegati tramite relazioni**.

Non è però una scelta da fare necessariamente per ogni singolo campo: devi ragionare sul significato dei dati.

## **1. Quando usare una proprietà**

Usa una proprietà quando il dato descrive un'entità e non ha bisogno di esistere autonomamente nel grafo.

Per esempio, per `Game`:

```
(:Game {
    igdb_id: 1,
    title: "Thief II: The Metal Age",
    release_date: "2000-03-21",
    steam_positive_ratio: 94.63,
    metacritic_metascore: 87
})
```

Titolo, data di uscita e punteggi sono proprietà del gioco.

## **2. Quando usare una relazione**

Usa una relazione quando il dato rappresenta un collegamento significativo tra due entità.

Per esempio:

```
(Game)-[:HAS_GENRE]->(Genre)
(Game)-[:DEVELOPED_BY]->(Developer)
(Game)-[:HAS_THEME]->(Theme)
(Game)-[:HAS_REVIEW]->(Review)
```

In questo caso `Genre`, `Developer`, `Theme` e `Review` diventano nodi autonomi.

## **3. Applichiamolo al nostro database**

Questa sarebbe la nostra prima classificazione:

| Campo MongoDB             | Rappresentazione Neo4j    |
| ------------------------- | ------------------------- |
| `igdb.name`               | Proprietà di Game         |
| `igdb.first_release_date` | Proprietà di Game         |
| `igdb.genres`             | Relazione con Genre       |
| `igdb.platforms`          | Relazione con Platform    |
| `igdb.themes`             | Relazione con Theme       |
| `igdb.developers`         | Relazione con Developer   |
| `igdb.collections`        | Relazione con Collection  |
| `igdb.franchises`         | Relazione con Franchise   |
| `hltb`                    | Proprietà di Game         |
| `metacritic`              | Proprietà di Game         |
| `steam`                   | Proprietà di Game         |
| `opencritic`              | Proprietà di Game         |
| `reviews`                 | Nodi Review + relazione   |
| `speedruns`               | Nodi Speedrun + relazioni |

## **4. La regola che ti consiglio di ricordare**

Proprietà

**Descrive un'entità?**

Esempio: un gioco ha un titolo, una data di uscita e un punteggio.

Nodo + relazione

**Rappresenta un'entità con cui voglio navigare nel grafo?**

Esempio: voglio trovare tutti i giochi sviluppati da uno studio oppure tutti i giochi che condividono un genere.

Una cosa importante: non devi trasformare ogni campo in un nodo. Se lo facessi, il grafo diventerebbe inutilmente complesso.

**Il modello deve essere guidato dalle operazioni che vuoi eseguire (OP1–OP9)**: una relazione è particolarmente utile quando vuoi attraversarla per rispondere a una query.

Ed è proprio questa la decisione progettuale più importante da documentare nell'Homework 2.
