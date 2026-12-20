// Individuare il percorso minimo tra il giocatore X (xko2g798)
// e un rivale individuato tramite OP3 (1xy3wpwj).

MATCH (a:Speedrunner {player_id: 'xko2g798'}),
      (b:Speedrunner {player_id: '1xy3wpwj'})

MATCH p = shortestPath(
    (a)-[:PERFORMED_BY|HAS_SPEEDRUN*1..8]-(b)
)

RETURN
    a.player_id AS player_id,
    b.player_id AS rival_id,
    p AS shortest_path,
    length(p) AS hops;