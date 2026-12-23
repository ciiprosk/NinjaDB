// Dato il giocatore 'xko2g798' (X), trovare gli altri speedrunner 
// che competono negli stessi giochi e nelle stesse categorie, 
// confrontando i rispettivi tempi e individuando i rivali più competitivi.

MATCH (x:Speedrunner {player_id: 'xko2g798'})
      <-[:PERFORMED_BY]-(s:Speedrun)
      <-[:HAS_SPEEDRUN]-(g:Game)
MATCH (s)-[:IN_CATEGORY]->(c:Category)
WHERE s.primary_time_s > 0

// Miglior tempo di X dato un gioco g e una categoria c
WITH g, c,
count(s) AS x_runs, //per scegliere le coppie g-c più giocate da X
min(s.primary_time_s) AS x_best_time
ORDER BY x_runs DESC LIMIT 20

// Miglior tempo di ogni altro giocatore
MATCH (g)-[:HAS_SPEEDRUN]->(r:Speedrun)
      -[:IN_CATEGORY]->(c)
MATCH (r)-[:PERFORMED_BY]->(p:Speedrunner)
WHERE r.primary_time_s > 0
  AND p.player_id <> 'xko2g798' //escludo il giocatore X
  AND p.player_id <> 'guest' //escludo i giocatori non registrati

// Differenza tra i tempi col valore assoluto
WITH g, c, x_runs, x_best_time, p,
     min(r.primary_time_s) AS rival_best_time,
     abs(x_best_time - min(r.primary_time_s)) AS difference

// Selezione del rivale più vicino
ORDER BY g.igdb_id, c.category_id, difference, p.player_id
WITH g, c, x_runs, x_best_time,
     collect({
         rival_id: p.player_id,
         rival_best_time: rival_best_time,
         difference: difference
     })[0] AS rival     //grazie all'ORDER BY, siamo sicuri che 
                        //il primo elemento della collection sarà quello
                        //con differenza minima

RETURN
    g.igdb_id AS game_id,
    c.category_id AS category_id,
    g.title AS game,
    c.name AS category,
    x_runs,
    x_best_time,
    rival.rival_id AS rival_id,
    rival.rival_best_time AS rival_best_time,
    rival.difference AS time_difference

ORDER BY time_difference ASC; //tempi crescenti
