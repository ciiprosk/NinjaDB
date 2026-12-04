# Schemi Database (MongoDB JSON Schema)

> **Bozze non applicate.** Questi validator descrivono una possibile forma
> applicativa, non gli attuali documenti MongoDB. Nel database locale le
> collezioni sono `speedrun` e `recensioni`; nessuna delle 5.001.253 run ha
> `game_join_key`, quindi il validator SpeedRuns non è applicabile prima del
> mapping. `recensioni` contiene anche 771.400 documenti di metadati senza
> campi di recensione: il validator Reviews non può essere applicato all'intera
> collezione così com'è. Inoltre `date` manca in 1.344.635 recensioni
> classificate. Profilare e separare o gestire queste forme prima di attivare
> i validator.

## Speedrun (forma obiettivo dopo il mapping)

```javascript
{
  $jsonSchema: {
    bsonType: 'object',
    required: [
      '_id',
      'game_id',
      'game_join_key',
      'category_id',
      'player_id',
      'primary_time_s',
      'date',
      'platform_id'
    ],
    properties: {
      _id: {
        bsonType: 'string',
        minLength: 1,
        description: 'ID univoco della run proveniente da Speedrun.com, obbligatorio e non vuoto'
      },
      game_id: {
        bsonType: 'string',
        minLength: 1,
        description: 'ID originale del gioco su Speedrun.com, necessario per il mapping in fase di importazione'
      },
      game_join_key: {
        bsonType: 'string',
        minLength: 1,
        description: 'Chiave normalizzata per il collegamento diretto con il catalogo games (usata in OP1, OP3, OP6)'
      },
      category_id: {
        bsonType: 'string',
        minLength: 1,
        description: 'ID della categoria della speedrun, obbligatorio per filtrare e raggruppare (OP1, OP3, OP6)'
      },
      player_id: {
        bsonType: 'string',
        minLength: 1,
        description: 'ID del giocatore che ha effettuato la run, necessario per il conteggio dei runner distinti (OP3)'
      },
      primary_time_s: {
        bsonType: [
          'double',
          'int'
        ],
        minimum: 0,
        description: 'Tempo principale della run espresso in secondi; non può essere negativo'
      },
      video_url: {
        bsonType: [
          'string',
          'null'
        ],
        description: 'URL del video della run (opzionale)'
      },
      date: {
        bsonType: 'string',
        pattern: '^(197[1-9]|19[89][0-9]|20[0-9]{2})-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$',
        description: 'Data della run in formato YYYY-MM-DD a partire dal 1971, obbligatoria'
      },
      platform_id: {
        bsonType: [
          'string',
          'null'
        ],
        minLength: 1,
        description: 'ID della piattaforma su Speedrun.com, obbligatorio'
      },
      emulated: {
        bsonType: 'bool',
        description: 'Flag booleano che indica se la run è stata eseguita su emulatore (opzionale)'
      },
      region_id: {
        bsonType: 'string',
        description: 'ID della regione del gioco (opzionale)'
      }
    }
  }
}
```

## Reviews (solo documenti di recensione classificati)

```javascript
{
  $jsonSchema: {
    bsonType: 'object',
    required: [
      '_id',
      'game',
      'source',
      'source_type',
      'score',
      'text',
      'author'
    ],
    properties: {
      _id: {
        bsonType: 'objectId',
        description: 'Identificatore ObjectId generato automaticamente da MongoDB, obbligatorio'
      },
      game: {
        bsonType: 'object',
        required: [
          'join_key',
          'igdb_id'
        ],
        description: 'Sotto-documento con i riferimenti e metadati del gioco recensito',
        properties: {
          join_key: {
            bsonType: 'string',
            minLength: 1,
            description: 'Chiave normalizzata obbligatoria per collegare la recensione al catalogo games'
          },
          igdb_id: {
            bsonType: 'int',
            minimum: 0,
            description: 'ID IGDB del gioco, intero obbligatorio non negativo'
          },
          steam_appid: {
            bsonType: [
              'int',
              'null'
            ],
            minimum: 0,
            description: 'AppID Steam del gioco (opzionale/nullabile, intero non negativo)'
          },
          game_type: {
            bsonType: 'array',
            items: {
              bsonType: 'string'
            },
            description: 'Coorti riconosciute per il gioco (opzionale, array di stringhe)'
          },
          genres: {
            bsonType: 'array',
            items: {
              bsonType: 'string'
            },
            description: 'Generi associati al gioco (opzionale, array di stringhe)'
          },
          steam_appid_match_status: {
            bsonType: 'string',
            description: 'Esito del matching con Steam AppID (opzionale)'
          },
          game_type_match_status: {
            bsonType: 'string',
            description: 'Esito del matching della coorte (opzionale)'
          }
        }
      },
      source: {
        'enum': [
          'steam',
          'metacritic',
          'opencritic',
          'unknown'
        ],
        description: 'Fonte normalizzata della recensione, obbligatoria'
      },
      source_type: {
        'enum': [
          'user',
          'critic',
          'unknown'
        ],
        description: 'Tipologia dell autore della recensione, obbligatoria'
      },
      source_original: {
        bsonType: 'string',
        description: 'Valore originale della fonte prima della normalizzazione (opzionale)'
      },
      score: {
        bsonType: 'object',
        required: [
          'raw',
          'kind'
        ],
        description: 'Sotto-documento contenente il punteggio originale e normalizzato',
        properties: {
          raw: {
            bsonType: [
              'double',
              'int',
              'bool'
            ],
            description: 'Valore originale del voto: numerico o raccomandazione booleana Steam'
          },
          kind: {
            'enum': [
              'numeric',
              'recommendation'
            ],
            description: 'Tipo di valutazione: numerica o raccomandazione'
          },
          normalized_100: {
            bsonType: [
              'int',
              'null'
            ],
            minimum: 0,
            maximum: 100,
            description: 'Punteggio normalizzato su scala 0-100, oppure null se non convertibile'
          }
        }
      },
      date: {
        bsonType: [
          'date',
          'null'
        ],
        description: 'Data della recensione in formato BSON Date UTC (opzionale/nullabile)'
      },
      date_raw: {
        bsonType: [
          'string',
          'int',
          'double',
          'null'
        ],
        description: 'Valore originale della data quando non convertibile in BSON Date (opzionale/nullabile)'
      },
      text: {
        bsonType: 'string',
        minLength: 10,
        description: 'Testo della recensione obbligatorio, con lunghezza minima di 10 caratteri'
      },
      author: {
        bsonType: 'string',
        minLength: 1,
        description: 'Autore della recensione, obbligatorio'
      },
      publication_name: {
        bsonType: [
          'string',
          'null'
        ],
        description: 'Testata giornalistica o pubblicazione per recensioni della critica (opzionale/nullabile)'
      },
      platform: {
        bsonType: [
          'string',
          'null'
        ],
        description: 'Piattaforma di gioco dichiarata nella recensione (opzionale/nullabile)'
      },
      voted_up: {
        bsonType: [
          'bool',
          'null'
        ],
        description: 'Raccomandazione positiva o negativa per recensioni Steam (opzionale/nullabile)'
      },
      playtime_forever_hours: {
        bsonType: [
          'double',
          'int',
          'null'
        ],
        minimum: 0,
        description: 'Ore totali giocate dall autore al momento della recensione, non negative (opzionale/nullabile)'
      }
    }
  }
}
```
