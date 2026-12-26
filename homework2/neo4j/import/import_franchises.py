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

CSV_FILE = BASE_DIR / "franchises.csv"
BATCH_SIZE = 1000


# ==========================================
# LETTURA E VALIDAZIONE CSV
# ==========================================

def read_franchises():
    franchises = []

    with open(
        CSV_FILE,
        mode="r",
        encoding="utf-8-sig",
        newline=""
    ) as file:
        reader = csv.DictReader(file)

        required_columns = {"name"}

        if not reader.fieldnames or not required_columns.issubset(reader.fieldnames):
            raise ValueError(
                f"Colonne CSV mancanti. Richieste: {required_columns}"
            )

        for row_number, row in enumerate(reader, start=2):
            name = (row["name"] or "").strip()

            if not name:
                raise ValueError(
                    f"Franchise senza nome alla riga {row_number}"
                )

            franchises.append({"name": name})

    # Controllo duplicati esatti nel CSV.
    names = [franchise["name"] for franchise in franchises]

    if len(names) != len(set(names)):
        raise ValueError("Sono presenti nomi Franchise duplicati nel CSV")

    return franchises


# ==========================================
# IMPORTAZIONE IN NEO4J
# ==========================================

def import_franchises(tx, franchises):
    query = """
    UNWIND $franchises AS franchise

    MERGE (f:Franchise {
        name: franchise.name
    })
    """

    tx.run(
        query,
        franchises=franchises
    ).consume()


# ==========================================
# MAIN
# ==========================================

def main():

    franchises = read_franchises()

    print(f"Franchise lette dal CSV: {len(franchises)}")

    driver = GraphDatabase.driver(
        NEO4J_URI,
        auth=(NEO4J_USERNAME, NEO4J_PASSWORD)
    )

    try:
        driver.verify_connectivity()
        print("Connessione a Neo4j riuscita!")

        with driver.session(database="ninjaDB") as session:

            # ==========================================
            # CREAZIONE VINCOLO DI UNICITÀ
            # ==========================================

            session.run("""
                CREATE CONSTRAINT franchise_name_unique
                IF NOT EXISTS
                FOR (f:Franchise)
                REQUIRE f.name IS UNIQUE
            """).consume()

            print("Vincolo franchise_name_unique verificato!")

            # ==========================================
            # IMPORTAZIONE A GRUPPI DI 1000
            # ==========================================
            total = len(franchises)

            for start in range(0, total, BATCH_SIZE):
                batch = franchises[start:start + BATCH_SIZE]

                session.execute_write(
                    import_franchises,
                    batch
                )

                processed = min(start + len(batch), total)

                print(f"Importate: {processed}/{total}")

            # Verifica dei nomi del CSV effettivamente presenti in Neo4j
            names = [franchise["name"] for franchise in franchises]

            result = session.run("""
                UNWIND $names AS name
                MATCH (f:Franchise {name: name})
                RETURN count(DISTINCT f) AS imported
            """, names=names)

            imported = result.single()["imported"]

            # Conteggio complessivo dei nodi Franchise
            result = session.run("""
                MATCH (f:Franchise)
                RETURN count(f) AS total
            """)

            total_in_neo4j = result.single()["total"]

            print("\n================================")
            print("IMPORTAZIONE COMPLETATA!")
            print("================================")
            print(f"Franchise lette dal CSV: {total}")
            print(f"Franchise del CSV verificate in Neo4j: {imported}")
            print(f"Nodi Franchise complessivi in Neo4j: {total_in_neo4j}")

            if imported != total:
                raise RuntimeError(
                    "Verifica finale non superata: alcuni nomi del CSV "
                    "non risultano presenti in Neo4j."
                )

    finally:
        driver.close()


if __name__ == "__main__":
    main()
