// ============================================================================
// CRUD - 04_delete.js: Cancellazione e ripristino integrita' denormalizzata
// ============================================================================
use ninjaDB;

print("=== OP_D1: Rimozione run di test e ricalcolo Top 10 reale su leaderboards ===");

// 1a. Elimina eventuali run fittizie di test dalla collezione master speedruns
printjson(
  db.speedruns.deleteMany({ _id: { $regex: "^run_test_" } })
);

// 1b. Ricalcola i 10 migliori tempi reali da speedruns per ripopolare la finestra del Subset Pattern
const realTop10 = db.speedruns.aggregate([
  { $match: { igdb_id: 527, category_id: "7dg8pg24" } },
  { $sort: { primary_time_s: 1 } },
  { $limit: 10 },
  {
    $project: {
      _id: 0,
      run_id: "$_id",
      player_id: 1,
      primary_time_s: 1,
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
]).toArray();

const realTotalRuns = db.speedruns.countDocuments({ igdb_id: 527, category_id: "7dg8pg24" });

// 1c. Aggiorna leaderboards ripristinando esattamente 10 elementi e il conteggio reale (139)
printjson(
  db.leaderboards.updateOne(
    { _id: "527:7dg8pg24" },
    {
      $set: {
        total_runs: NumberInt(realTotalRuns),
        top_runs: realTop10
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
   Estrae da speedruns (Single Source of Truth) le 10 run più veloci reali per il gioco 527
   e categoria "7dg8pg24", ordinando per primary_time_s crescente (1) e formattando il campo
   date come stringa "YYYY-MM-DD" per rispettare il validatore $jsonSchema di leaderboards.

3. db.leaderboards.updateOne({ _id: "527:7dg8pg24" }, { $set: ... }):
   Individua la classifica tramite chiave primaria _id (accesso diretto O(1)) e sovrascrive
   total_runs (con NumberInt per rispettare il tipo BSON a 32 bit) e top_runs, riportando la
   finestra del Subset Pattern esattamente a 10 elementi completi (evitando che resti a 9).
*/


print("\n=== OP_D2: Eliminazione eventuale recensione di test e riallineamento contatori Steam ===");

// Se in 01_create.js e' stata inserita una recensione di test (_id: "rev_test_op1_527"), la eliminiamo
const delRev = db.reviews.deleteOne({ _id: "rev_test_op1_527" });
printjson(delRev);

if (delRev.deletedCount === 1) {
  printjson(
    db.games.updateOne(
      { _id: 527 },
      {
        $inc: {
          "steam.total_reviews": NumberInt(-1),
          "steam.total_positive": NumberInt(-1)
        },
        $pull: {
          "reviews.steam_users": { review_id: "rev_test_op1_527" }
        }
      }
    )
  );
}

/*
SPIEGAZIONE OP_D2 (ELIMINAZIONE RECENSIONE DI TEST E RIALLINEAMENTO CONTATORI):
1. const delRev = db.reviews.deleteOne({ _id: "rev_test_op1_527" }):
   Cerca nella collezione reviews la recensione fittizia di test con _id "rev_test_op1_527"
   e la cancella dal database, salvando l'esito nella variabile delRev.

2. printjson(delRev):
   Stampa il risultato della cancellazione (deletedCount: 1 se trovata ed eliminata, 0 altrimenti).

3. if (delRev.deletedCount === 1) { ... }:
   Controllo di integrità referenziale applicativa: esegue il riallineamento su games solo se
   la recensione è stata effettivamente eliminata, evitando decrementi a vuoto se lo script
   viene rieseguito più volte.

4. db.games.updateOne({ _id: 527 }, ...):
   Individua il gioco Serious Sam 3: BFE (_id: 527) nella collezione games ed esegue due
   aggiornamenti atomici:
   - $inc: decrementa di 1 (con NumberInt(-1)) sia steam.total_reviews sia steam.total_positive.
   - $pull: rimuove l'anteprima della recensione eliminata dall'array embedded a finestra fissa
     reviews.steam_users (Subset Pattern), mantenendo le collezioni perfettamente sincronizzate.
*/


/* OUTPUT ATTESO 

  acknowledged: true,
  deletedCount: 1
}

{
  acknowledged: true,
  insertedId: null,
  matchedCount: 1,
  modifiedCount: 1,
  upsertedCount: 0
}

{
  acknowledged: true,
  deletedCount: 0
}

*/
