//Calcolare l'attività speedrun per gioco e categoria di speedrun, 
//confrontandola con le metriche del gioco


//stiamo cercando relazioni gioco-speedrun-categoria
MATCH (g:Game)-[:HAS_SPEEDRUN]->(s:Speedrun)-[:IN_CATEGORY]->(c:Category)

WITH g, c,
     count(s) AS n_runs, 
     min(s.primary_time_s) AS best_time,
     avg(s.primary_time_s) AS average_time

ORDER BY n_runs DESC //decrescente, quindi dal maggior numero di run
LIMIT 10 //max 10 risultati per coerenza con l'homework 1

RETURN
    g.igdb_id AS game_id,
    g.title AS game,
    c.category_id AS category_id,
    c.name AS category,
    n_runs,
    best_time,
    average_time,
    g.metacritic_score AS metacritic_score,
    g.steam_positive_ratio AS steam_positive_ratio,
    g.steam_total_reviews AS steam_total_reviews,
    g.opencritic_average_score AS opencritic_average_score,
    g.hltb_count_backlog AS hltb_backlog,
    g.hltb_count_total AS hltb_total;

