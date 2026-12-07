/* COSA FA QUESTO UPDATE 
1. ($push + $each + $sort + $slice: 10):
Prende l'array top_runs esistente (che ha 10 elementi, da 321 s a 485 s).

Accoda la nuova run run_test_op6_527 (400.5 s) portando temporaneamente l'array a 11 elementi.

Riordina tutti gli 11 sub-documenti per primary_time_s crescente (1), mettendo 400.5 s al 5° posto (dopo 396 s e prima di 452 s).

Taglia l'array ai primi 10 elementi ($slice: 10), espellendo automaticamente il vecchio 10° classificato (mk4g73xy da 485 s).

Tutto questo avviene in un'unica operazione atomica sul documento, senza race condition.

2. Modifica mirata di un singolo sub-documento dentro l'array (operatore posizionale $):
Nel filtro { _id: "527:7dg8pg24", "top_runs.run_id": "run_test_op6_527" }, MongoDB individua l'indice esatto dell'elemento che ha run_id == "run_test_op6_527" (cioè l'indice 4, corrispondente al 5° posto).

Nel $set, il segnaposto $ in "top_runs.$.video_url" viene sostituito automaticamente da MongoDB con quell'indice (top_runs.4.video_url), aggiornando solo il link video di quella specifica run senza toccare gli altri 9 record della classifica.
*/

use ninjaDB

// 1. UPDATE su array annidato + UPSERT (OP6 - parte 2):
//    Inserisce run_test_op6_527 (400.5s) al 5° posto in top_runs e scarta il 10° (mk4g73xy - 485s)
db.leaderboards.updateOne(
  { _id: "527:7dg8pg24" },
  {
    $setOnInsert: {
      igdb_id: NumberInt(527),
      game_id: "n268oo1p",
      category_id: "7dg8pg24",
      category_name: "Any%"
    },
    $inc: { total_runs: NumberInt(1) },
    $push: {
      top_runs: {
        $each: [{
          run_id: "run_test_op6_527",
          player_id: "player_test_527",
          primary_time_s: 400.5,
          date: "2026-12-07",
          video_url: "https://youtu.be/test_serious_sam_3_op6",
          platform_id: "8gej2n93",
          emulated: false
        }],
        $sort: { primary_time_s: 1 },
        $slice: 10
      }
    }
  },
  { upsert: true } // update o insert come abbiamo già visto sopra!!
);

// 2. UPDATE posizionale ($) su elemento dell'array annidato top_runs
// quetsa update serve a memorizzare l'inidce della tun nella top 10 e 
//inserisce l'url del video 
db.leaderboards.updateOne(
  { _id: "527:7dg8pg24", "top_runs.run_id": "run_test_op6_527" },
  {
    $set: {
      "top_runs.$.video_url": "https://youtu.be/test_serious_sam_3_op6_verified"
    }
  }
);


/* funzionamento della push 
$push: dice a MongoDB che vogliamo aggiungere elementi dentro l'array annidato top_runs.

$each: [ ... ]: è obbligatorio ogni volta che usiamo $sort o $slice dentro un $push; passa l'elenco dei nuovi oggetti da accodare (in questo caso 1 solo oggetto: la nostra run da 400.5 s). Temporaneamente l'array passa da 10 a 11 elementi.

$sort: { primary_time_s: 1 }: riordina subito tutti gli 11 oggetti dentro top_runs in ordine crescente (1) rispetto al tempo in secondi. La nostra run (400.5 s) si posiziona così al 5° posto (dopo 396 s e prima di 452 s).

$slice: 10: taglia l'array mantenendo solo i primi 10 elementi (dal 1° al 10°) e scartando l'11° in fondo (il vecchio record da 485 s). Questo garantisce che l'array non cresca mai all'infinito.
*/


/* OUPUT DOPO UPDATE
{
  _id: '527:7dg8pg24',
  total_runs: 140,
  top_runs: [
    {
      run_id: 'zg60e9jm',
      player_id: 'j0we4km8',
      primary_time_s: 396,
      date: '2025-08-31',
      video_url: 'https://www.youtube.com/watch?v=NvslFWsqVVk',
      platform_id: '8gej2n93',
      emulated: false
    },
    {
      run_id: 'run_test_op6_527',
      player_id: 'player_test_527',
      primary_time_s: 400.5,
      date: '2026-12-07',
      video_url: 'https://youtu.be/test_serious_sam_3_op6_verified',
      platform_id: '8gej2n93',
      emulated: false
    },
    {
      run_id: 'y6pw046m',
      player_id: 'kjpr2ry8',
      primary_time_s: 452,
      date: '2019-03-24',
      video_url: 'https://www.youtube.com/watch?v=arR_PHVoSZc',
      platform_id: '8gej2n93',
      emulated: false
    }
  ]
}

*/
