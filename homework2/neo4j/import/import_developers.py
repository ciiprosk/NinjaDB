
import csv
import os
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase


# ==========================================
# CONFIGURAZIONE .env
# ==========================================

BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
load_dotenv(ROOT_DIR / ".env")

NEO4J_URI = os.getenv("NEO4J_URI")
NEO4J_USERNAME = os.getenv("NEO4J_USERNAME")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")

if not all([NEO4J_URI, NEO4J_USERNAME, NEO4J_PASSWORD]):
    raise ValueError("Controllare le credenziali nel file .env")


# ==========================================
# PERCORSO CSV
# ==========================================

CSV_FILE = BASE_DIR / "neo4j_developers_v5.csv"

BATCH_SIZE = 1000


# ==========================================
# CONVERSIONE NOMI ORIGINALI IN LISTA
# ==========================================

def convert_to_list(value):
    if not value or not value.strip():
        return []

    return [
        item.strip()
        for item in value.split(" | ")
        if item.strip()
    ]


# ==========================================
# LETTURA CSV
# ==========================================

def read_developers():

    developers = []

    with open(
        CSV_FILE,
        mode="r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        required_columns = {
            "company_id",
            "name",
            "source_names"
        }

        if not reader.fieldnames or not required_columns.issubset(
            reader.fieldnames
        ):
            raise ValueError(
                f"Colonne CSV mancanti. Richieste: {required_columns}"
            )

        for row in reader:

            company_id = (row["company_id"] or "").strip()
            name = (row["name"] or "").strip()

            if not company_id:
                raise ValueError(
                    "Trovato Developer senza company_id"
                )

            if not name:
                raise ValueError(
                    f"Developer senza nome. ID: {company_id}"
                )

            developers.append({
                "company_id": company_id,
                "name": name,
                "source_names": convert_to_list(
                    row["source_names"]
                )
            })

    # Controllo ID duplicati nel CSV
    ids = [d["company_id"] for d in developers]

    if len(ids) != len(set(ids)):
        raise ValueError(
            "Sono presenti company_id duplicati nel CSV"
        )

    return developers


# ==========================================
# IMPORTAZIONE IN NEO4J
# ==========================================

def import_developers(tx, developers):

    query = """
    UNWIND $developers AS developer

    MERGE (d:Developer {
        company_id: developer.company_id
    })

    SET
        d.name = developer.name,
        d.source_names = developer.source_names
    """

    tx.run(
        query,
        developers=developers
    ).consume()


# ==========================================
# MAIN
# ==========================================

def main():

    developers = read_developers()

    print(
        f"Developer letti dal CSV: {len(developers)}"
    )

    driver = GraphDatabase.driver(
        NEO4J_URI,
        auth=(NEO4J_USERNAME, NEO4J_PASSWORD)
    )

    try:

        driver.verify_connectivity()
        print("Connessione a Neo4j riuscita!")

        with driver.session(database="ninjaDB") as session:

            # Vincolo di unicità
            session.run("""
                CREATE CONSTRAINT developer_company_id_unique
                IF NOT EXISTS
                FOR (d:Developer)
                REQUIRE d.company_id IS UNIQUE
            """).consume()

            print("Vincolo di unicità verificato!")

            # Importazione a gruppi di 1000
            total = len(developers)

            for start in range(0, total, BATCH_SIZE):

                batch = developers[
                    start:start + BATCH_SIZE
                ]

                session.execute_write(
                    import_developers,
                    batch
                )

                processed = min(
                    start + len(batch),
                    total
                )

                print(
                    f"Importati: {processed}/{total}"
                )

            # Verifica finale
            result = session.run("""
                MATCH (d:Developer)
                RETURN count(d) AS total
            """)

            total_in_neo4j = result.single()["total"]

            print("\n================================")
            print("IMPORTAZIONE COMPLETATA!")
            print("================================")

            print(
                f"Developer letti dal CSV: {total}"
            )

            print(
                f"Nodi Developer presenti in Neo4j: "
                f"{total_in_neo4j}"
            )

            # Controllo relazioni: non ne creiamo in questo script
            result = session.run("""
                MATCH (:Game)-[r:DEVELOPED_BY]->(:Developer)
                RETURN count(r) AS total
            """)

            relationships = result.single()["total"]

            print(
                f"Relazioni DEVELOPED_BY presenti: "
                f"{relationships}"
            )

    finally:
        driver.close()


if __name__ == "__main__":
    main()
