# Schemi Database (MongoDB JSON Schema)

## Games (`ninjaDB.games`)

```javascript
{
  $jsonSchema: {
    bsonType: 'object',
    required: [
      '_id',
      'igdb'
    ],
    properties: {
      _id: {
        bsonType: 'int',
        minimum: 0,
        description: 'Identificatore numerico univoco del gioco (ID IGDB), obbligatorio e non negativo'
      },
      join_key: {
        bsonType: ['string', 'null'],
        description: 'Chiave testuale normalizzata per il collegamento con reviews e fonti esterne (opzionale/nullabile per 11 titoli privi di chiave univoca)'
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
            bsonType: ['string', 'null'],
            pattern: '^\\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])',
            description: 'Data di prima uscita in formato ISO 8601 (YYYY-MM-DD...), opzionale/nullabile'
          },
          genres: {
            bsonType: 'array',
            items: { bsonType: 'string' },
            description: 'Generi del gioco (opzionale, array di stringhe)'
          },
          platforms: {
            bsonType: 'array',
            items: { bsonType: 'string' },
            description: 'Piattaforme su cui è disponibile il gioco (opzionale, array di stringhe)'
          },
          themes: {
            bsonType: 'array',
            items: { bsonType: 'string' },
            description: 'Temi narrativi o di gameplay del gioco (opzionale, array di stringhe)'
          },
          collections: {
            bsonType: 'array',
            items: { bsonType: 'string' },
            description: 'Serie o collezioni a cui appartiene il gioco, usate per raggruppamento in OP5 (opzionale)'
          },
          franchises: {
            bsonType: 'array',
            items: { bsonType: 'string' },
            description: 'Franchise associati al gioco (opzionale, array di stringhe)'
          },
          developers: {
            bsonType: 'array',
            items: { bsonType: 'string' },
            description: 'Studi di sviluppo del gioco, usati per confronto in OP5 (opzionale)'
          }
        }
      },
      hltb: {
        bsonType: 'object',
        description: 'Sotto-documento opzionale con conteggi e tempi di completamento da HowLongToBeat (in secondi)',
        properties: {
          count_playing: { bsonType: ['int', 'null'], minimum: 0 },
          count_backlog: { bsonType: ['int', 'null'], minimum: 0, description: 'Utenti in backlog, usato in OP4' },
          count_comp: { bsonType: ['int', 'null'], minimum: 0 },
          count_retired: { bsonType: ['int', 'null'], minimum: 0 },
          count_total: { bsonType: ['int', 'null'], minimum: 0 },
          comp_main: { bsonType: ['int', 'null'], minimum: 0 },
          comp_main_med: { bsonType: ['int', 'null'], minimum: 0 },
          comp_plus: { bsonType: ['int', 'null'], minimum: 0 },
          comp_plus_med: { bsonType: ['int', 'null'], minimum: 0 },
          comp_100: { bsonType: ['int', 'null'], minimum: 0 },
          comp_100_med: { bsonType: ['int', 'null'], minimum: 0 },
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
          metascore: { bsonType: ['int', 'double', 'null'], minimum: 0, maximum: 100 },
          metascore_count: { bsonType: ['int', 'null'], minimum: 0 },
          userscore: { bsonType: ['int', 'double', 'null'], minimum: 0, maximum: 100 },
          userscore_count: { bsonType: ['int', 'null'], minimum: 0 }
        }
      },
      steam: {
        bsonType: 'object',
        description: 'Sotto-documento opzionale con metriche di gradimento e popolarità da Steam (OP2)',
        properties: {
          metascore: { bsonType: ['int', 'double', 'null'], minimum: 0, maximum: 100 },
          userscore: { bsonType: ['int', 'double', 'null'], minimum: 0, maximum: 100 },
          is_metacritic_fallback: { bsonType: ['bool', 'null'] },
          peak_ccu: { bsonType: ['int', 'null'], minimum: 0 },
          median_playtime_forever: { bsonType: ['int', 'null'], minimum: 0 },
          total_positive: { bsonType: ['int', 'null'], minimum: 0 },
          total_negative: { bsonType: ['int', 'null'], minimum: 0 },
          total_reviews: { bsonType: ['int', 'null'], minimum: 0 },
          positive_ratio: { bsonType: ['double', 'int', 'null'], minimum: 0, maximum: 100 }
        }
      },
      opencritic: {
        bsonType: 'object',
        description: 'Sotto-documento opzionale con metriche aggregate da OpenCritic (OP4)',
        properties: {
          average_score: { bsonType: ['double', 'int', 'null'], minimum: 0, maximum: 100 },
          reviews_count: { bsonType: ['int', 'null'], minimum: 0 }
        }
      },
      games_source_join_keys: {
        bsonType: 'array',
        items: { bsonType: 'string' },
        description: 'Chiavi di join storiche associate al gioco in fase di deduplicazione'
      },
      reviews: {
        bsonType: 'object',
        description: 'Subset Pattern: campione rappresentativo di recensioni della critica e utenti Steam incorporato nel documento gioco',
        properties: {
          critic_reviews: { bsonType: 'array' },
          steam_users: { bsonType: 'array' }
        }
      }
    }
  }
}

```

## Reviews (`ninjaDB.reviews`)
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
      'text'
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
            bsonType: ['int', 'null'],
            minimum: 0,
            description: 'AppID Steam del gioco (opzionale/nullabile)'
          },
          game_type: {
            bsonType: 'array',
            items: { bsonType: 'string' },
            description: 'Coorti riconosciute per il gioco (opzionale, array di stringhe)'
          },
          genres: {
            bsonType: 'array',
            items: { bsonType: 'string' },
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
        enum: ['steam', 'metacritic', 'opencritic', 'unknown'],
        description: 'Fonte normalizzata della recensione, obbligatoria'
      },
      source_type: {
        enum: ['user', 'critic', 'unknown'],
        description: 'Tipologia dell autore della recensione, obbligatoria'
      },
      source_original: {
        bsonType: 'string',
        description: 'Valore originale della fonte prima della normalizzazione (opzionale)'
      },
      score: {
        bsonType: 'object',
        description: 'Sotto-documento contenente il punteggio originale e normalizzato (polimorfico tra critica e Steam)',
        properties: {
          raw: {
            bsonType: ['double', 'int', 'bool', 'null'],
            description: 'Valore originale del voto: numerico o booleano (opzionale, assente su Steam)'
          },
          kind: {
            enum: ['numeric', 'recommendation'],
            description: 'Tipo di valutazione: numerica o raccomandazione (opzionale)'
          },
          normalized_100: {
            bsonType: ['int', 'double', 'null'],
            minimum: 0,
            maximum: 100,
            description: 'Punteggio normalizzato su scala 0-100, oppure null su Steam'
          }
        }
      },
      date: {
        bsonType: ['date', 'null'],
        description: 'Data della recensione in formato BSON Date UTC (opzionale/nullabile)'
      },
      date_raw: {
        bsonType: ['string', 'int', 'double', 'null'],
        description: 'Valore originale della data quando non convertibile in BSON Date (opzionale/nullabile)'
      },
      text: {
        bsonType: 'string',
        minLength: 1,
        description: 'Testo della recensione obbligatorio e non vuoto'
      },
      author: {
        bsonType: ['string', 'null'],
        description: 'Autore della recensione (opzionale/nullabile, assente su Steam e in molte recensioni della critica)'
      },
      publication_name: {
        bsonType: ['string', 'null'],
        description: 'Testata giornalistica per recensioni della critica (opzionale/nullabile)'
      },
      platform: {
        bsonType: ['string', 'null'],
        description: 'Piattaforma di gioco dichiarata nella recensione (opzionale/nullabile)'
      },
      voted_up: {
        bsonType: ['bool', 'null'],
        description: 'Raccomandazione positiva o negativa per recensioni Steam (opzionale/nullabile)'
      },
      playtime_forever_hours: {
        bsonType: ['double', 'int', 'null'],
        minimum: 0,
        description: 'Ore totali giocate dall autore al momento della recensione, non negative (opzionale/nullabile)'
      }
    }
  }
}
```

## Speedruns (`ninjaDB.speedruns)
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
      'text'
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
            bsonType: ['int', 'null'],
            minimum: 0,
            description: 'AppID Steam del gioco (opzionale/nullabile)'
          },
          game_type: {
            bsonType: 'array',
            items: { bsonType: 'string' },
            description: 'Coorti riconosciute per il gioco (opzionale, array di stringhe)'
          },
          genres: {
            bsonType: 'array',
            items: { bsonType: 'string' },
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
        enum: ['steam', 'metacritic', 'opencritic', 'unknown'],
        description: 'Fonte normalizzata della recensione, obbligatoria'
      },
      source_type: {
        enum: ['user', 'critic', 'unknown'],
        description: 'Tipologia dell autore della recensione, obbligatoria'
      },
      source_original: {
        bsonType: 'string',
        description: 'Valore originale della fonte prima della normalizzazione (opzionale)'
      },
      score: {
        bsonType: 'object',
        description: 'Sotto-documento contenente il punteggio originale e normalizzato (polimorfico tra critica e Steam)',
        properties: {
          raw: {
            bsonType: ['double', 'int', 'bool', 'null'],
            description: 'Valore originale del voto: numerico o booleano (opzionale, assente su Steam)'
          },
          kind: {
            enum: ['numeric', 'recommendation'],
            description: 'Tipo di valutazione: numerica o raccomandazione (opzionale)'
          },
          normalized_100: {
            bsonType: ['int', 'double', 'null'],
            minimum: 0,
            maximum: 100,
            description: 'Punteggio normalizzato su scala 0-100, oppure null su Steam'
          }
        }
      },
      date: {
        bsonType: ['date', 'null'],
        description: 'Data della recensione in formato BSON Date UTC (opzionale/nullabile)'
      },
      date_raw: {
        bsonType: ['string', 'int', 'double', 'null'],
        description: 'Valore originale della data quando non convertibile in BSON Date (opzionale/nullabile)'
      },
      text: {
        bsonType: 'string',
        minLength: 1,
        description: 'Testo della recensione obbligatorio e non vuoto'
      },
      author: {
        bsonType: ['string', 'null'],
        description: 'Autore della recensione (opzionale/nullabile, assente su Steam e in molte recensioni della critica)'
      },
      publication_name: {
        bsonType: ['string', 'null'],
        description: 'Testata giornalistica per recensioni della critica (opzionale/nullabile)'
      },
      platform: {
        bsonType: ['string', 'null'],
        description: 'Piattaforma di gioco dichiarata nella recensione (opzionale/nullabile)'
      },
      voted_up: {
        bsonType: ['bool', 'null'],
        description: 'Raccomandazione positiva o negativa per recensioni Steam (opzionale/nullabile)'
      },
      playtime_forever_hours: {
        bsonType: ['double', 'int', 'null'],
        minimum: 0,
        description: 'Ore totali giocate dall autore al momento della recensione, non negative (opzionale/nullabile)'
      }
    }
  }
}
```

## LeaderBoard (`ninjaDB.leaderboards)
```javascript
{
  $jsonSchema: {
    bsonType: 'object',
    required: [
      '_id',
      'igdb_id',
      'category_id',
      'total_runs',
      'top_runs'
    ],
    properties: {
      _id: {
        bsonType: 'string',
        minLength: 1,
        description: 'Chiave composta univoca nel formato "<igdb_id>:<category_id>"'
      },
      igdb_id: {
        bsonType: 'int',
        minimum: 0,
        description: 'ID IGDB del gioco, obbligatorio e non negativo'
      },
      game_id: {
        bsonType: ['string', 'null'],
        description: 'ID di riferimento del gioco su Speedrun.com (opzionale)'
      },
      category_id: {
        bsonType: 'string',
        minLength: 1,
        description: 'ID della categoria della classifica, obbligatorio'
      },
      category_name: {
        bsonType: ['string', 'null'],
        description: 'Nome leggibile della categoria (es. Any%, 100%)'
      },
      total_runs: {
        bsonType: 'int',
        minimum: 1,
        description: 'Numero totale di run valide registrate per questa coppia gioco/categoria'
      },
      top_runs: {
        bsonType: 'array',
        minItems: 1,
        maxItems: 10,
        description: 'Bounded Array Pattern: migliori 10 run ordinate per primary_time_s crescente',
        items: {
          bsonType: 'object',
          required: ['run_id', 'player_id', 'primary_time_s'],
          properties: {
            run_id: { bsonType: 'string', minLength: 1 },
            player_id: { bsonType: 'string', minLength: 1 },
            primary_time_s: { bsonType: ['double', 'int'], minimum: 0 },
            date: { bsonType: ['string', 'null'] },
            video_url: { bsonType: ['string', 'null'] },
            platform_id: { bsonType: ['string', 'null'] },
            emulated: { bsonType: ['bool', 'null'] }
          }
        }
      }
    }
  }
}
```