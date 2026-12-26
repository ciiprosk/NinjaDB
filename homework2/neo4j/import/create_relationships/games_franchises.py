
import csv
import os
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase


# ==========================================
# CONFIGURAZIONE .ENV
# ==========================================

BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent.parent
load_dotenv(ROOT_DIR / ".env")

NEO4J_URI = os.getenv("NEO4J_URI")
NEO4J_USERNAME = os.getenv("NEO4J_USERNAME")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")

if not all([NEO4J_URI, NEO4J_USERNAME, NEO4J_PASSWORD]):
    raise ValueError("Controllare le credenziali nel file .env")


# ==========================================
# CONFIGURAZIONE CSV
# ==========================================

CSV_FILE = BASE_DIR / "franchises_games.csv"
BATCH_SIZE = 1000


# ==========================================
# LETTURA CSV
# ==========================================

def read_relationships():

    rows = []

    with open(
        CSV_FILE,
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        required = {"name", "igdb_id"}

        if not required.issubset(reader.fieldnames or []):
            raise ValueError("Colonne CSV mancanti")

        for row_number, row in enumerate(reader, start=2):

            name = (row["name"] or "").strip()

            if not name:
                raise ValueError(
                    f"Franchise senza nome alla riga {row_number}"
                )

            try:
                igdb_id = int(row["igdb_id"])
            except (ValueError, TypeError):
                raise ValueError(
                    f"igdb_id non valido alla riga {row_number}"
                )

            rows.append({
                "name": name,
                "igdb_id": igdb_id
            })

    # Controllo coppie duplicate
    pairs = [
        (r["name"], r["igdb_id"])
        for r in rows
    ]

    if len(pairs) != len(set(pairs)):
        raise ValueError(
            "Sono presenti coppie Franchise-Game duplicate"
        )

    return rows


# ==========================================
# IMPORTAZIONE RELAZIONI
# ==========================================

def import_relationships(tx, rows):

    query = """
    UNWIND $rows AS row

    OPTIONAL MATCH (g:Game {igdb_id: row.igdb_id})
    OPTIONAL MATCH (f:Franchise {name: row.name})

    WITH row, g, f

    FOREACH (_ IN CASE
        WHEN g IS NOT NULL AND f IS NOT NULL THEN [1]
        ELSE []
    END |
        MERGE (g)-[:BELONGS_TO_FRANCHISE]->(f)
    )

    RETURN
        count(*) AS processed,

        sum(CASE
            WHEN g IS NOT NULL AND f IS NOT NULL
            THEN 1 ELSE 0
        END) AS linked,

        sum(CASE
            WHEN g IS NULL
            THEN 1 ELSE 0
        END) AS missing_games,

        sum(CASE
            WHEN f IS NULL
            THEN 1 ELSE 0
        END) AS missing_franchises
    """

    return tx.run(query, rows=rows).single().data()


# ==========================================
# MAIN
# ==========================================

def main():

    rows = read_relationships()

    print(f"Associazioni lette dal CSV: {len(rows)}")

    driver = GraphDatabase.driver(
        NEO4J_URI,
        auth=(NEO4J_USERNAME, NEO4J_PASSWORD)
    )

    try:

        driver.verify_connectivity()

        print("Connessione a Neo4j riuscita!")

        with driver.session(database="ninjaDB") as session:

            # Vincolo di unicità Franchise
            session.run("""
                CREATE CONSTRAINT franchise_name_unique
                IF NOT EXISTS
                FOR (f:Franchise)
                REQUIRE f.name IS UNIQUE
            """).consume()

            totals = {
                "processed": 0,
                "linked": 0,
                "missing_games": 0,
                "missing_franchises": 0
            }

            # Importazione a batch
            for start in range(0, len(rows), BATCH_SIZE):

                batch = rows[start:start + BATCH_SIZE]

                result = session.execute_write(
                    import_relationships,
                    batch
                )

                for key in totals:
                    totals[key] += result[key]

                print(
                    f"Elaborate: "
                    f"{min(start + len(batch), len(rows))}/{len(rows)}"
                )

            # Verifica finale
            result = session.run("""
                MATCH (:Game)-[r:BELONGS_TO_FRANCHISE]->(:Franchise)
                RETURN count(r) AS total
            """)

            total_relationships = result.single()["total"]

            print("\n================================")
            print("IMPORTAZIONE COMPLETATA")
            print("================================")

            print(f"Righe CSV: {totals['processed']}")
            print(f"Associazioni collegate: {totals['linked']}")
            print(f"Giochi mancanti: {totals['missing_games']}")
            print(f"Franchise mancanti: {totals['missing_franchises']}")

            print(
                f"Relazioni totali nel grafo: "
                f"{total_relationships}"
            )

    finally:
        driver.close()


if __name__ == "__main__":
    main()
