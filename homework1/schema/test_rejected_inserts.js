// Test negativi dei validatori JSON Schema di NinjaDB.
// Eseguire DOPO schema.js:
// mongosh "mongodb://localhost:27017" --file test_rejected_inserts.js
//
// I test tentano inserimenti non validi nelle collezioni reali.
// Se un documento venisse accettato inaspettatamente, lo script lo elimina
// subito per non lasciare dati di test nel database.

const DB_NAME = "ninjaDB";
const targetDb = db.getSiblingDB(DB_NAME);
const testSuffix = Date.now().toString();

const testCases = [
  {
    collection: "games",
    description: "games: _id deve essere un intero",
    document: {
      _id: `schema_test_games_${testSuffix}`, // volutamente stringa: non valido
      join_key: "schematestgame",
      igdb: {
        name: "Schema Test Game"
      }
    }
  },
  {
    collection: "reviews",
    description: "reviews: source deve appartenere all'enum previsto",
    document: {
      _id: new ObjectId(),
      game: {
        join_key: "schematestgame",
        igdb_id: NumberInt(123456)
      },
      source: "invalid_source", // valore non ammesso
      source_type: "user",
      score: {},
      text: "Recensione di test per la validazione"
    }
  },
  {
    collection: "speedruns",
    description: "speedruns: primary_time_s non può essere negativo",
    document: {
      _id: `schema_test_speedruns_${testSuffix}`,
      game_id: "schema-test-game",
      igdb_id: NumberInt(123456),
      category_id: "schema-test-category",
      player_id: "schema-test-player",
      primary_time_s: -120 // volutamente negativo
    }
  },
  {
    collection: "leaderboards",
    description: "leaderboards: top_runs non può contenere più di 10 elementi",
    document: {
      _id: `schema_test_leaderboards_${testSuffix}`,
      igdb_id: NumberInt(123456),
      category_id: "schema-test-category",
      total_runs: NumberInt(11),
      top_runs: Array.from({ length: 11 }, (_, i) => ({
        run_id: `schema-test-run-${i}`,
        player_id: `schema-test-player-${i}`,
        primary_time_s: i + 1
      }))
    }
  }
];

// Verifica preliminare: tutte le collezioni devono esistere e avere
// un validatore $jsonSchema applicato. In caso contrario i test non partono.
for (const testCase of testCases) {
  const infos = targetDb.getCollectionInfos({ name: testCase.collection });

  if (infos.length === 0) {
    throw new Error(`Collezione '${testCase.collection}' non trovata in '${DB_NAME}'.`);
  }

  const validator = infos[0].options && infos[0].options.validator;
  if (!validator || !validator.$jsonSchema) {
    throw new Error(
      `La collezione '${testCase.collection}' non ha un validatore $jsonSchema. ` +
      "Eseguire prima schema.js."
    );
  }
}

print(`Avvio dei test negativi sul database '${DB_NAME}'...`);

let passed = 0;

for (const testCase of testCases) {
  const collection = targetDb.getCollection(testCase.collection);

  try {
    const result = collection.insertOne(testCase.document);

    // Se l'inserimento viene accettato, il validatore non ha bloccato
    // il documento: rimuoviamo immediatamente il record di prova.
    collection.deleteOne({ _id: result.insertedId });

    throw new Error(
      `TEST FALLITO: '${testCase.collection}' ha accettato un documento non valido.`
    );
  } catch (error) {
    if (error.code === 121 || error.codeName === "DocumentValidationFailure") {
      print(`OK - ${testCase.description} -> inserimento rifiutato (errore 121).`);
      passed++;
    } else {
      throw error;
    }
  }
}

print(`\nRisultato: ${passed}/${testCases.length} test negativi superati.`);