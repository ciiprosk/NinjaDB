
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

CSV_FILE = BASE_DIR / "neo4j_game_developers_v5.csv"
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

        required = {
            "game_id",
            "company_id",
            "source_name",
            "matched_company_name",
            "status"
        }

        if not required.issubset(reader.fieldnames or []):
            raise ValueError("Colonne CSV mancanti")

        for row_number, row in enumerate(reader, start=2):

            game_id = int(row["game_id"])
            company_id = (row["company_id"] or "").strip()

            if not company_id:
                raise ValueError(
                    f"company_id mancante alla riga {row_number}"
                )

            rows.append({
                "game_id": game_id,
                "company_id": company_id,
                "source_name": row["source_name"] or None,
                "matched_company_name": row["matched_company_name"] or None,
                "status": row["status"]
            })

    # Controllo coppie duplicate
    pairs = [
        (r["game_id"], r["company_id"])
        for r in rows
    ]

    if len(pairs) != len(set(pairs)):
        raise ValueError("Sono presenti coppie Game-Developer duplicate")

    return rows


# ==========================================
# IMPORTAZIONE RELAZIONI
# ==========================================

def import_relationships(tx, rows):

    query = """
    UNWIND $rows AS row

    OPTIONAL MATCH (g:Game {igdb_id: row.game_id})
    OPTIONAL MATCH (d:Developer {company_id: row.company_id})

    WITH row, g, d

    FOREACH (_ IN CASE
        WHEN g IS NOT NULL AND d IS NOT NULL THEN [1]
        ELSE []
    END |
        MERGE (g)-[r:DEVELOPED_BY]->(d)
        SET
            r.source_name = row.source_name,
            r.matched_company_name = row.matched_company_name,
            r.match_status = row.status
    )

    RETURN
        count(*) AS processed,
        sum(CASE WHEN g IS NOT NULL AND d IS NOT NULL
            THEN 1 ELSE 0 END) AS linked,
        sum(CASE WHEN g IS NULL
            THEN 1 ELSE 0 END) AS missing_games,
        sum(CASE WHEN d IS NULL
            THEN 1 ELSE 0 END) AS missing_developers
    """

    return tx.run(query, rows=rows).single().data()


# ==========================================
# MAIN
# ==========================================

def main():

    rows = read_relationships()

    print(f"Relazioni lette dal CSV: {len(rows)}")

    driver = GraphDatabase.driver(
        NEO4J_URI,
        auth=(NEO4J_USERNAME, NEO4J_PASSWORD)
    )

    try:
        driver.verify_connectivity()

        print("Connessione a Neo4j riuscita!")

        with driver.session(database="ninjaDB") as session:

            totals = {
                "processed": 0,
                "linked": 0,
                "missing_games": 0,
                "missing_developers": 0
            }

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
                MATCH (:Game)-[r:DEVELOPED_BY]->(:Developer)
                RETURN count(r) AS total
            """)

            total_relationships = result.single()["total"]

            print("\n================================")
            print("IMPORTAZIONE COMPLETATA")
            print("================================")
            print(f"Righe CSV: {totals['processed']}")
            print(f"Associazioni collegate: {totals['linked']}")
            print(f"Giochi mancanti: {totals['missing_games']}")
            print(f"Developer mancanti: {totals['missing_developers']}")
            print(f"Relazioni totali nel grafo: {total_relationships}")

    finally:
        driver.close()


if __name__ == "__main__":
    main()
