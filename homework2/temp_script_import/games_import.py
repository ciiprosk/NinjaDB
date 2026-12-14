
import json
import os
from neo4j import GraphDatabase

# Configurazione
JSON_FILE = "mongodb_to_neo/ninjaDB.games.json"
BATCH_SIZE = 500

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "Farinotta01_")


def flatten_metrics(document):
    """Trasforma gli oggetti delle metriche in proprietà semplici."""
    props = {}

    for section in ["hltb", "metacritic", "steam", "opencritic"]:
        values = document.get(section) or {}

        for key, value in values.items():
            # Neo4j non accetta mappe annidate come proprietà.
            if isinstance(value, (str, int, float, bool)):
                props[f"{section}_{key}"] = value

    return props


def transform_game(doc):
    igdb = doc.get("igdb") or {}

    props = {
        "igdb_id": doc["_id"],
        "join_key": doc.get("join_key"),
        "title": igdb.get("name"),
        "release_date": igdb.get("first_release_date"),
    }

    props.update(flatten_metrics(doc))

    # Elimina i valori nulli
    props = {k: v for k, v in props.items() if v is not None}

    return {
        "igdb_id": doc["_id"],
        "props": props,
        "genres": igdb.get("genres") or [],
        "platforms": igdb.get("platforms") or [],
        "themes": igdb.get("themes") or [],
        "developers": igdb.get("developers") or [],
        "collections": igdb.get("collections") or [],
        "franchises": igdb.get("franchises") or [],
    }


def import_games(tx, rows):
    tx.run("""
        UNWIND $rows AS row
        MERGE (g:Game {igdb_id: row.igdb_id})
        SET g += row.props
    """, rows=rows)


RELATIONSHIPS = {
    "genres": ("Genre", "HAS_GENRE"),
    "platforms": ("Platform", "AVAILABLE_ON"),
    "themes": ("Theme", "HAS_THEME"),
    "developers": ("Developer", "DEVELOPED_BY"),
    "collections": ("Collection", "BELONGS_TO_COLLECTION"),
    "franchises": ("Franchise", "BELONGS_TO_FRANCHISE"),
}


def import_relationships(tx, rows, field, label, rel_type):
    query = f"""
        UNWIND $rows AS row
        MATCH (g:Game {{igdb_id: row.igdb_id}})
        UNWIND row.{field} AS value
        MERGE (n:{label} {{name: value}})
        MERGE (g)-[:{rel_type}]->(n)
    """
    tx.run(query, rows=rows)


def main():
    with open(JSON_FILE, "r", encoding="utf-8") as file:
        documents = json.load(file)

    games = [transform_game(doc) for doc in documents]

    print(f"Documenti letti: {len(games)}")

    driver = GraphDatabase.driver(
        NEO4J_URI,
        auth=(NEO4J_USER, NEO4J_PASSWORD)
    )

    with driver:
        driver.verify_connectivity()

        with driver.session() as session:

            # Vincolo di unicità
            session.run("""
                CREATE CONSTRAINT game_id_unique IF NOT EXISTS
                FOR (g:Game)
                REQUIRE g.igdb_id IS UNIQUE
            """).consume()

            # Importazione a blocchi
            for start in range(0, len(games), BATCH_SIZE):
                batch = games[start:start + BATCH_SIZE]

                session.execute_write(import_games, batch)

                for field, (label, rel_type) in RELATIONSHIPS.items():
                    session.execute_write(
                        import_relationships,
                        batch,
                        field,
                        label,
                        rel_type
                    )

                print(
                    f"Importati {min(start + BATCH_SIZE, len(games))}"
                    f"/{len(games)} giochi"
                )

    print("Importazione completata!")


if __name__ == "__main__":
    main()
