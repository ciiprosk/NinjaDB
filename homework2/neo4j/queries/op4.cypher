
PROFILE
MATCH (reference:Game {
    title: 'Baldur\'s Gate II: Shadows of Amn'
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

    UNION ALL

    WITH reference
    MATCH (reference)-[:DEVELOPED_BY]->(dev:Developer)<-[:DEVELOPED_BY]-(similar:Game)
    WHERE similar <> reference
    RETURN similar, count(DISTINCT dev) AS score

    UNION ALL

    WITH reference
    MATCH (reference)-[:BELONGS_TO_FRANCHISE]->(f:Franchise)<-[:BELONGS_TO_FRANCHISE]-(similar:Game)
    WHERE similar <> reference
    RETURN similar, count(DISTINCT f) AS score
}

WITH reference, similar, sum(score) AS similarita
ORDER BY similarita DESC
LIMIT 20

MATCH p = shortestPath(
    (reference)-[:HAS_GENRE|HAS_THEME|DEVELOPED_BY|BELONGS_TO_FRANCHISE*..4]-(similar)
)

RETURN
    similar.title AS gioco,
    similarita,
    length(p) AS distanza,
    [r IN relationships(p) | type(r)] AS percorso,
    similar.metacritic_score AS metacritic,
    similar.metacritic_user_score AS metacriticUserScore,
    similar.opencritic_average_score AS opencritic,
    similar.steam_positive_ratio AS steamPositiveRatio,
    similar.hltb_comp_main_med AS hltbMain,
    similar.hltb_plus_med AS hltbPlus,
    similar.hltb_comp_100_med AS hltbCompletionist

ORDER BY similarita DESC, distanza ASC
LIMIT 20;
