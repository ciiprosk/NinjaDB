MATCH (reference:Game {
    title: 'Baldur''s Gate II: Shadows of Amn'
})

CALL {
    WITH reference
    MATCH (reference)-[:HAS_GENRE]->(genre:Genre)<-[:HAS_GENRE]-(similar:Game)
    WHERE similar <> reference
    RETURN similar, count(DISTINCT genre) AS score

    UNION ALL

    WITH reference
    MATCH (reference)-[:HAS_THEME]->(theme:Theme)<-[:HAS_THEME]-(similar:Game)
    WHERE similar <> reference
    RETURN similar, count(DISTINCT theme) AS score
}

WITH similar, collect(score) AS scores
WITH similar, reduce(total = 0, s IN scores | total + s) AS similarita

RETURN
    similar.title AS gioco,
    similarita,
    similar.metacritic_score AS metacritic,
    similar.metacritic_user_score AS metacriticUserScore,
    similar.opencritic_average_score AS opencritic,
    similar.steam_positive_ratio AS steamPositiveRatio,
    similar.hltb_comp_main_med AS hltbMain,
    similar.hltb_plus_med AS hltbPlus,
    similar.hltb_comp_100_med AS hltbCompletionist

ORDER BY similarita DESC
LIMIT 20;
