
import csv
import os
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase


# --------------------------------------------------
# CONFIGURAZIONE
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

ENV_PATH = BASE_DIR.parents[1] / ".env"

load_dotenv(ENV_PATH)

NEO4J_URI = os.getenv("NEO4J_URI")
NEO4J_USERNAME = os.getenv("NEO4J_USERNAME")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")

DATABASE = "ninjaDB"

CSV_FILE = BASE_DIR / "games_platforms_resolved.csv"

BATCH_SIZE = 1000


if not all([NEO4J_URI, NEO4J_USERNAME, NEO4J_PASSWORD]):
    raise ValueError("Controllare le credenziali nel file .env")


# --------------------------------------------------
# LETTURA CSV
# --------------------------------------------------

def read_relationships():

    relationships = []

    with open(
        CSV_FILE,
        mode="r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        required_columns = {
            "igdb_id",
            "igdb_platform_name",
            "canonical_name",
            "status"
        }

        if not required_columns.issubset(reader.fieldnames or []):
            raise ValueError(
                f"Colonne mancanti nel CSV: {required_columns}"
            )

        for row in reader:

            igdb_id = (row["igdb_id"] or "").strip()
            igdb_platform_name = (
                row["igdb_platform_name"] or ""
            ).strip()
            canonical_name = (
                row["canonical_name"] or ""
            ).strip()
            status = (row["status"] or "").strip()

            if not all([
                igdb_id,
                igdb_platform_name,
                canonical_name,
                status
            ]):
                raise ValueError(
                    f"Riga incompleta nel CSV: {row}"
                )

            relationships.append({
                "igdb_id": int(igdb_id),
                "igdb_platform_name": igdb_platform_name,
                "canonical_name": canonical_name,
                "match_status": status
            })

    return relationships


# --------------------------------------------------
# CREAZIONE RELAZIONI
# --------------------------------------------------

def create_relationships(tx, relationships):

    query = """
    UNWIND $relationships AS row

    OPTIONAL MATCH (g:Game {
        igdb_id: row.igdb_id
    })

    OPTIONAL MATCH (p:Platform {
        canonical_name: row.canonical_name
    })

    WITH row, g, p

    FOREACH (_ IN CASE
        WHEN g IS NOT NULL AND p IS NOT NULL THEN [1]
        ELSE []
    END |

        MERGE (g)-[r:AVAILABLE_ON]->(p)

        SET
            r.igdb_platform_name = row.igdb_platform_name,
            r.match_status = row.match_status
    )

    RETURN
        count(*) AS processed,

        count(CASE
            WHEN g IS NOT NULL AND p IS NOT NULL
            THEN 1
        END) AS matched,

        count(CASE
            WHEN g IS NULL
            THEN 1
        END) AS missing_games,

        count(CASE
            WHEN p IS NULL
            THEN 1
        END) AS missing_platforms
    """

    result = tx.run(
        query,
        relationships=relationships
    )

    return result.single()


# --------------------------------------------------
# IMPORTAZIONE A BATCH
# --------------------------------------------------

def main():

    if not CSV_FILE.exists():
        raise FileNotFoundError(
            f"CSV non trovato: {CSV_FILE}"
        )

    relationships = read_relationships()

    print(
        f"Associazioni lette dal CSV: {len(relationships)}"
    )

    total_processed = 0
    total_matched = 0
    total_missing_games = 0
    total_missing_platforms = 0

    driver = GraphDatabase.driver(
        NEO4J_URI,
        auth=(NEO4J_USERNAME, NEO4J_PASSWORD)
    )

    try:

        driver.verify_connectivity()

        print("Connessione a Neo4j riuscita!")

        with driver.session(database=DATABASE) as session:

            for start in range(0, len(relationships), BATCH_SIZE):

                batch = relationships[
                    start:start + BATCH_SIZE
                ]

                result = session.execute_write(
                    create_relationships,
                    batch
                )

                total_processed += result["processed"]
                total_matched += result["matched"]
                total_missing_games += result["missing_games"]
                total_missing_platforms += result["missing_platforms"]

                print(
                    f"Processate {total_processed} "
                    f"/ {len(relationships)} associazioni"
                )

        print("\n--- RISULTATO IMPORTAZIONE ---")

        print(f"Associazioni processate: {total_processed}")
        print(f"Relazioni Game-Platform trovate: {total_matched}")
        print(f"Game mancanti: {total_missing_games}")
        print(f"Platform mancanti: {total_missing_platforms}")

    finally:
        driver.close()
        print("\nConnessione Neo4j chiusa.")


if __name__ == "__main__":
    main()
