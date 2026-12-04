# Schemi Database (MongoDB JSON Schema)

## Games

```{
  $jsonSchema: {
    bsonType: 'object',
    required: [
      '_id',
      'join_key',
      'igdb'
    ],
    properties: {
      _id: {
        bsonType: 'int',
        minimum: 0,
        description: 'Identificatore numerico univoco del gioco (ID IGDB), obbligatorio e non negativo'
      },
      join_key: {
        bsonType: 'string',
        minLength: 1,
        description: 'Chiave normalizzata obbligatoria per il collegamento con reviews, speedruns e leaderboards'
      },
      igdb: {
        bsonType: 'object',
        required: [
          'name'
        ],
        description: 'Sotto-documento obbligatorio con i metadati anagrafici del gioco provenienti da IGDB',
        properties: {
          name: {
            bsonType: 'string',
            minLength: 1,
            description: 'Titolo ufficiale del gioco, obbligatorio e non vuoto'
          },
          first_release_date: {
            bsonType: [
              'string',
              'null'
            ],
            pattern: '^\\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])',
            description: 'Data di prima uscita in formato ISO 8601 (YYYY-MM-DD...), opzionale/nullabile'
          },
          genres: {
            bsonType: 'array',
            items: {
              bsonType: 'string'
            },
            description: 'Generi del gioco (opzionale, array di stringhe)'
          },
          platforms: {
            bsonType: 'array',
            items: {
              bsonType: 'string'
            },
            description: 'Piattaforme su cui è disponibile il gioco (opzionale, array di stringhe)'
          },
          themes: {
            bsonType: 'array',
            items: {
              bsonType: 'string'
            },
            description: 'Temi narrativi o di gameplay del gioco (opzionale, array di stringhe)'
          },
          collections: {
            bsonType: 'array',
            items: {
              bsonType: 'string'
            },
            description: 'Serie o collezioni a cui appartiene il gioco, usate per raggruppamento in OP5 (opzionale)'
          },
          franchises: {
            bsonType: 'array',
            items: {
              bsonType: 'string'
            },
            description: 'Franchise associati al gioco (opzionale, array di stringhe)'
          },
          developers: {
            bsonType: 'array',
            items: {
              bsonType: 'string'
            },
            description: 'Studi di sviluppo del gioco, usati per confronto in OP5 (opzionale)'
          }
        }
      },
      hltb: {
        bsonType: 'object',
        description: 'Sotto-documento opzionale con conteggi e tempi di completamento da HowLongToBeat (in secondi)',
        properties: {
          count_playing: {
            bsonType: ['int', 'null'],
            minimum: 0,
            description: 'Utenti che stanno attualmente giocando al titolo'
          },
          count_backlog: {
            bsonType: ['int', 'null'],
            minimum: 0,
            description: 'Utenti che hanno il gioco in backlog, usato come filtro/ordinamento in OP4'
          },
          count_comp: {
            bsonType: ['int', 'null'],
            minimum: 0,
            description: 'Utenti che hanno completato il gioco'
          },
          count_retired: {
            bsonType: ['int', 'null'],
            minimum: 0,
            description: 'Utenti che hanno abbandonato il gioco'
          },
          count_total: {
            bsonType: ['int', 'null'],
            minimum: 0,
            description: 'Totale utenti registrati su HLTB per questo gioco'
          },
          comp_main: {
            bsonType: ['int', 'null'],
            minimum: 0,
            description: 'Tempo medio storia principale in secondi'
          },
          comp_main_med: {
            bsonType: ['int', 'null'],
            minimum: 0,
            description: 'Tempo mediano storia principale in secondi'
          },
          comp_plus: {
            bsonType: ['int', 'null'],
            minimum: 0,
            description: 'Tempo medio storia principale + extra in secondi'
          },
          comp_plus_med: {
            bsonType: ['int', 'null'],
            minimum: 0,
            description: 'Tempo mediano storia principale + extra in secondi'
          },
          comp_100: {
            bsonType: ['int', 'null'],
            minimum: 0,
            description: 'Tempo medio completamento al 100% in secondi'
          },
          comp_100_med: {
            bsonType: ['int', 'null'],
            minimum: 0,
            description: 'Tempo mediano completamento al 100% in secondi'
          },
          platform_breakdown: {
            bsonType: 'array',
            description: 'Suddivisione opzionale dei tempi di completamento per piattaforma',
            items: {
              bsonType: 'object',
              properties: {
                platform_comp_main: { bsonType: ['int', 'null'], minimum: 0 },
                platform_comp_plus: { bsonType: ['int', 'null'], minimum: 0 },
                platform_comp_100: { bsonType: ['int', 'null'], minimum: 0 },
                platform_comp_low: { bsonType: ['int', 'null'], minimum: 0 },
                platform_comp_high: { bsonType: ['int', 'null'], minimum: 0 }
              }
            }
          }
        }
      },
      metacritic: {
        bsonType: 'object',
        description: 'Sotto-documento opzionale con valutazioni della critica e degli utenti da Metacritic (OP2, OP4)',
        properties: {
          metascore: {
            bsonType: ['int', 'double', 'null'],
            minimum: 0,
            maximum: 100,
            description: 'Punteggio medio della critica su scala 0-100'
          },
          metascore_count: {
            bsonType: ['int', 'null'],
            minimum: 0,
            description: 'Numero di recensioni della critica su Metacritic'
          },
          userscore: {
            bsonType: ['int', 'double', 'null'],
            minimum: 0,
            maximum: 100,
            description: 'Punteggio medio degli utenti su scala 0-100'
          },
          userscore_count: {
            bsonType: ['int', 'null'],
            minimum: 0,
            description: 'Numero di valutazioni degli utenti su Metacritic'
          }
        }
      },
      steam: {
        bsonType: 'object',
        description: 'Sotto-documento opzionale con metriche di gradimento e popolarità da Steam (OP2)',
        properties: {
          metascore: {
            bsonType: ['int', 'double', 'null'],
            minimum: 0,
            maximum: 100,
            description: 'Metascore associato alla scheda Steam (scala 0-100)'
          },
          userscore: {
            bsonType: ['int', 'double', 'null'],
            minimum: 0,
            maximum: 100,
            description: 'Punteggio utenti Steam su scala 0-100'
          },
          is_metacritic_fallback: {
            bsonType: ['bool', 'null'],
            description: 'Flag booleano che indica se il metascore in steam è un fallback preso da Metacritic'
          },
          peak_ccu: {
            bsonType: ['int', 'null'],
            minimum: 0,
            description: 'Picco di giocatori contemporanei su Steam'
          },
          median_playtime_forever: {
            bsonType: ['int', 'null'],
            minimum: 0,
            description: 'Tempo di gioco mediano complessivo'
          },
          total_positive: {
            bsonType: ['int', 'null'],
            minimum: 0,
            description: 'Numero totale di recensioni positive su Steam (usato in OP2)'
          },
          total_negative: {
            bsonType: ['int', 'null'],
            minimum: 0,
            description: 'Numero totale di recensioni negative su Steam'
          },
          total_reviews: {
            bsonType: ['int', 'null'],
            minimum: 0,
            description: 'Numero totale di recensioni Steam (usato in OP2)'
          },
          positive_ratio: {
            bsonType: ['double', 'int', 'null'],
            minimum: 0,
            maximum: 100,
            description: 'Percentuale/rapporto di recensioni positive su Steam'
          }
        }
      },
      opencritic: {
        bsonType: 'object',
        description: 'Sotto-documento opzionale con metriche aggregate da OpenCritic (OP4)',
        properties: {
          average_score: {
            bsonType: ['double', 'int', 'null'],
            minimum: 0,
            maximum: 100,
            description: 'Media dei voti OpenCritic su scala 0-100'
          },
          reviews_count: {
            bsonType: ['int', 'null'],
            minimum: 0,
            description: 'Numero di recensioni OpenCritic (usato in OP4 per filtrare giochi poco recensiti)'
          }
        }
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
