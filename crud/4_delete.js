// ============================================================================
// CRUD - 04_delete.js: Cancellazione e ripristino integrita' denormalizzata
// ============================================================================
// Seleziona il database di lavoro 'ninjaDB'
use ninjaDB;

print("=== OP_D1: Rimozione run di test e ricalcolo Top 10 reale su leaderboards ===");

// 1a. Cancellazione dalla Single Source of Truth (collezione 'speedruns')
// Elimina tutti i documenti fittizi di test il cui _id inizia (^) con "run_test_"
printjson(
  db.speedruns.deleteMany({ _id: { $regex: "^run_test_" } })
);

// 1b. Ricalcolo della classifica reale da 'speedruns' (Subset Pattern)
// Estrae le 10 run reali piu' veloci per ripristinare la finestra completa della Top 10
const realTop10 = db.speedruns.aggregate([
  // Filtra le run appartenenti al gioco Serious Sam 3: BFE (igdb_id: 527) e categoria Any%
  { $match: { igdb_id: NumberInt(527), category_id: "7dg8pg24" } },
  // Ordina per tempo crescente (1 = dal tempo piu' basso al piu' alto)
  { $sort: { primary_time_s: 1 } },
  // Mantiene solo i primi 10 record (Bounded Array Pattern: max 10 elementi)
  { $limit: 10 },
  // Proietta i campi nello stesso identico formato richiesto dal $jsonSchema di 'leaderboards'
  {
    $project: {
      _id: 0, // Esclude l'_id originale della collezione speedruns
      run_id: "$_id", // Rinomina _id in run_id come previsto dal sub-documento top_runs
      player_id: 1,
      primary_time_s: 1,
      // Normalizza il campo date in stringa "YYYY-MM-DD" qualora fosse un oggetto BSON Date
      date: {
        $cond: [
          { $eq: [{ $type: "$date" }, "date"] },
          { $dateToString: { format: "%Y-%m-%d", date: "$date" } },
          "$date"
        ]
      },
      video_url: 1,
      platform_id: 1,
      emulated: 1
    }
  }
]).toArray(); // Converte il cursore dell'aggregazione in un array JavaScript

// Conta il numero totale di run valide rimaste per aggiornare il contatore denormalizzato
const realTotalRuns = db.speedruns.countDocuments({
  igdb_id: NumberInt(527),
  category_id: "7dg8pg24"
});

// 1c. Riallineamento della collezione denormalizzata 'leaderboards'
// Sovrascrive total_runs e top_runs evitando che l'array resti monco con 9 elementi dopo il delete
printjson(
  db.leaderboards.updateOne(
    { _id: "527:7dg8pg24" }, // Accesso diretto tramite chiave primaria composta O(1)
    {
      $set: {
        total_runs: NumberInt(realTotalRuns), // Forza tipo intero a 32 bit per il validatore
        top_runs: realTop10 // Ripristina i 10 migliori tempi reali
      }
    }
  )
);

/*
SPIEGAZIONE OP_D1 (RIMOZIONE RUN DI TEST E RICALCOLO TOP 10):
1. db.speedruns.deleteMany({ _id: { $regex: "^run_test_" } }):
   Cerca ed elimina in un'unica operazione tutti i documenti nella collezione master
   speedruns il cui _id inizia (^) con il prefisso "run_test_", ripulendo i record
   sintetici creati nei test prima di ricalcolare la classifica.

2. db.speedruns.aggregate([...]):
   Estrae da speedruns (Single Source of Truth) le 10 run piu' veloci reali per il gioco 527
   e categoria "7dg8pg24", ordinando per primary_time_s crescente (1) e formattando il campo
   date come stringa "YYYY-MM-DD" per rispettare il validatore $jsonSchema di leaderboards.

3. db.leaderboards.updateOne({ _id: "527:7dg8pg24" }, { $set: ... }):
   Individua la classifica tramite chiave primaria _id (accesso diretto O(1)) e sovrascrive
   total_runs (con NumberInt per rispettare il tipo BSON a 32 bit) e top_runs, riportando la
   finestra del Subset Pattern esattamente a 10 elementi completi (evitando che resti a 9).
*/


print("\n=== OP_D2: Eliminazione recensione di test e riallineamento contatori Steam ===");

// Definisce l'ObjectId della recensione di test inserita in 1_createSpeedrunReview.js
const testRevId = ObjectId("693540000000000000000527");

// 2a. Elimina la recensione dalla collezione master 'reviews' e salva l'esito
const delRev = db.reviews.deleteOne({ _id: testRevId });
printjson(delRev);

// 2b. Controllo di integrita' applicativa: aggiorna 'games' solo se la delete ha rimosso 1 documento
if (delRev.deletedCount === 1) {
  printjson(
    db.games.updateOne(
      { _id: NumberInt(527) }, // Individua Serious Sam 3: BFE tramite chiave primaria int
      {
        // Decrementa di 1 i contatori aggregati denormalizzati nella scheda gioco
        $inc: {
          "steam.total_reviews": NumberInt(-1),
          "steam.total_positive": NumberInt(-1)
        },
        // Rimuove dall'array annidato 'reviews.steam_users' l'elemento con review_id corrispondente
        $pull: {
          "reviews.steam_users": { review_id: testRevId }
        }
      }
    )
  );
}

/*
SPIEGAZIONE OP_D2 (ELIMINAZIONE RECENSIONE DI TEST E RIALLINEAMENTO CONTATORI):
1. const delRev = db.reviews.deleteOne({ _id: testRevId }):
   Cerca nella collezione reviews la recensione fittizia di test inserita in 01_create.js
   tramite il suo ObjectId e la cancella dal database, salvando l'esito in delRev.

2. printjson(delRev):
   Stampa il risultato della cancellazione (deletedCount: 1 se trovata ed eliminata, 0 se gia' rimossa).

3. if (delRev.deletedCount === 1) { ... }:
   Controllo di integrita' referenziale applicativa (idempotenza): esegue il riallineamento su
   games solo se la recensione e' stata effettivamente eliminata, evitando decrementi a vuoto
   qualora lo script venisse rieseguito piu' volte.

4. db.games.updateOne({ _id: NumberInt(527) }, ...):
   Individua il gioco Serious Sam 3: BFE (_id: 527) nella collezione games ed esegue due
   aggiornamenti atomici:
   - $inc: decrementa di 1 (con NumberInt(-1)) sia steam.total_reviews sia steam.total_positive.
   - $pull: rimuove l'anteprima della recensione eliminata dall'array embedded a finestra fissa
     reviews.steam_users (Subset Pattern), mantenendo le collezioni perfettamente sincronizzate.
*/


/* OUTPUT ATTESO (eseguendo 04_delete.js subito dopo 01_create e 03_update):

// 1a. Output deleteMany su speedruns:
{
  acknowledged: true,
  deletedCount: 1
}

// 1c. Output updateOne su leaderboards (ripristina 139 run e 10 elementi reali):
{
  acknowledged: true,
  insertedId: null,
  matchedCount: 1,
  modifiedCount: 1,
  upsertedCount: 0
}

// 2a. Output deleteOne su reviews:
{
  acknowledged: true,
  deletedCount: 1
}

// 2b. Output updateOne su games ($inc negativo + $pull su reviews.steam_users):
{
  acknowledged: true,
  insertedId: null,
  matchedCount: 1,
  modifiedCount: 1,
  upsertedCount: 0
}
*/
