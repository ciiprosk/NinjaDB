// schema.js
// Applica i validatori JSON Schema alle quattro collezioni di NinjaDB.
// Eseguire con mongosh: mongosh "<URI_MONGODB>" schema.js

const DB_NAME = "ninjaDB";
const targetDb = db.getSiblingDB(DB_NAME);

// ==============================
// GAMES
// ==============================
const gamesValidator = {
  $jsonSchema: {
    bsonType: 'object',
    required: [
      '_id',
      'igdb',
      'join_key'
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
	  pattern: '^[\\p{Ll}\\p{Lo}\\p{N}]+$',
	  description: 'Chiave testuale normalizzata obbligatoria (caratteri alfanumerici Unicode senza maiuscole né separatori) per il collegamento con reviews e fonti esterne'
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
              description: 'Chiavi di join storiche associate al gioco in fase di ETL (includono sia il titolo normalizzato sia la variante "<titolo>_<anno>" per disambiguare gli omonimi)'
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
};

// ==============================
// REVIEWS
// ==============================
const reviewsValidator = {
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
            enum: ['Indie', 'Mainstream'],
            description: 'Coorte produttiva del gioco: Indie o Mainstream'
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
};

// ==============================
// SPEEDRUNS
// ==============================
const speedrunsValidator = {
  $jsonSchema: {
    bsonType: 'object',
    required: [
	  '_id',
	  'game_id',
	  'igdb_id',
	  'category_id',
	  'player_id',
	  'primary_time_s'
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
        description: 'ID originale del gioco su Speedrun.com, obbligatorio'
      },
      igdb_id: {
	  bsonType: 'int',
	  minimum: 0,
	  description: 'ID canonico IGDB del gioco, obbligatorio e non negativo'
	},
      category_id: {
        bsonType: 'string',
        minLength: 1,
        description: 'ID della categoria della speedrun, obbligatorio per filtrare e raggruppare (OP1, OP3, OP6)'
      },
      category_name: {
        bsonType: ['string', 'null'],
        description: 'Nome leggibile della categoria (es. Any%, 100%), opzionale/nullabile'
      },
      player_id: {
        bsonType: 'string',
        minLength: 1,
        description: 'ID del giocatore che ha effettuato la run, necessario per il conteggio dei runner distinti (OP3)'
      },
      primary_time_s: {
        bsonType: ['double', 'int'],
        minimum: 0,
        description: 'Tempo principale della run espresso in secondi; non può essere negativo'
      },
      video_url: {
        bsonType: ['string', 'null'],
        description: 'URL del video della run (opzionale)'
      },
      date: {
        bsonType: ['string', 'null'],
        pattern: '^(197[1-9]|19[89][0-9]|20[0-9]{2})-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$',
        description: 'Data della run in formato YYYY-MM-DD a partire dal 1971 (opzionale/nullabile)'
      },
      platform_id: {
        bsonType: ['string', 'null'],
        description: 'ID della piattaforma su Speedrun.com (opzionale/nullabile)'
      },
      emulated: {
        bsonType: ['bool', 'null'],
        description: 'Flag booleano che indica se la run è stata eseguita su emulatore (opzionale)'
      },
      region_id: {
        bsonType: ['string', 'null'],
        description: 'ID della regione del gioco (opzionale)'
      }
    }
  }
};

// ==============================
// LEADERBOARDS
// ==============================
const leaderboardsValidator = {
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
};

// ==============================
// Applicazione dei validatori
// ==============================
const validators = {
  games: gamesValidator,
  reviews: reviewsValidator,
  speedruns: speedrunsValidator,
  leaderboards: leaderboardsValidator
};

// Verifica prima che tutte le collezioni esistano, per evitare una
// configurazione parziale dovuta a una collezione mancante.
const existingCollections = new Set(targetDb.getCollectionNames());
const missingCollections = Object.keys(validators).filter(
  name => !existingCollections.has(name)
);

if (missingCollections.length > 0) {
  throw new Error(
    `Nel database ${DB_NAME} mancano le collezioni: ${missingCollections.join(", ")}. ` +
    "Creare o importare prima le collezioni e poi rieseguire schema.js."
  );
}

for (const [collectionName, validator] of Object.entries(validators)) {
  const result = targetDb.runCommand({
    collMod: collectionName,
    validator: validator,
    validationLevel: "strict",
    validationAction: "error"
  });

  if (result.ok !== 1) {
    throw new Error(
      `Impossibile applicare il validatore a ${collectionName}: ${JSON.stringify(result)}`
    );
  }

  print(`Validatore applicato correttamente a ${DB_NAME}.${collectionName}`);
}

print("Tutti i validatori sono stati applicati.");
