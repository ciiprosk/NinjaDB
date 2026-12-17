```cypher
// Top 10 speedrun categoria "Any%" per Marvel's Spider-Man (igdb_id: 19565)

MATCH (g:Game {igdb_id: 19565})-[:HAS_SPEEDRUN]->(s:Speedrun)-[:IN_CATEGORY]->(c:Category {name: "Any%"})
OPTIONAL MATCH (s)-[:PERFORMED_BY]->(p:Speedrunner)
OPTIONAL MATCH (s)-[:ON_PLATFORM]->(pl:Platform)
WITH g, c, s, p, pl
ORDER BY s.primary_time_s ASC
LIMIT 10
RETURN
  g.igdb_id AS igdb_id,
  g.title AS game_title,
  c.category_id AS category_id,
  c.name AS category_name,
  collect({
    run_id: s.run_id,
    player_id: p.player_id,
    primary_time_s: s.primary_time_s,
    date: s.date,
    video_url: s.video_url,
    platform: pl.canonical_name,
    emulated: s.emulated
  }) AS top_runs;
```
