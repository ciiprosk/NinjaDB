"""Importa i temi da MongoDB a Neo4j.

Legge ninjaDB.games.igdb.themes, dove i temi sono stringhe semplici.
Crea i nodi :Theme anche se i nodi :Game non sono ancora presenti.
Quando trova il Game corrispondente (tramite igdb_id = MongoDB _id),
crea anche la relazione (:Game)-[:HAS_THEME]->(:Theme).

Lo script è idempotente: può essere eseguito nuovamente dopo l'importazione
ufficiale dei Game per completare le relazioni mancanti.
"""

import os
from itertools import islice
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase
from pymongo import MongoClient


# -----------------------------------------------------------------------------
# Configurazione
# -----------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
load_dotenv(ROOT_DIR / ".env")

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
MONGO_DB = os.getenv("MONGO_DB", "ninjaDB")
MONGO_COLLECTION = os.getenv("MONGO_COLLECTION", "games")

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USERNAME = os.getenv("NEO4J_USERNAME", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")
NEO4J_DATABASE = os.getenv("NEO4J_DATABASE", "ninjaDB")

BATCH_SIZE = int(os.getenv("BATCH_SIZE", "500"))


# -----------------------------------------------------------------------------
# Preparazione dei documenti MongoDB
# -----------------------------------------------------------------------------
def transform_game_document(document):
    """Restituisce igdb_id e temi normalizzati per un documento games."""
    if "_id" not in document:
        raise ValueError("Trovato un documento games senza _id.")

    igdb = document.get("igdb") or {}
    if not isinstance(igdb, dict):
        raise ValueError(
            f"Documento {document.get('_id')!r}: il campo 'igdb' non è un oggetto."
        )

    raw_themes = igdb.get("themes") or []
    if not isinstance(raw_themes, list):
        raise ValueError(
            f"Documento {document['_id']!r}: 'igdb.themes' non è un array."
        )

    themes = []
    seen = set()
    for value in raw_themes:
        if value is None:
            continue
        if not isinstance(value, str):
            raise ValueError(
                f"Documento {document['_id']!r}: tema non testuale {value!r}. "
                "Lo script si aspetta stringhe semplici, come nell'esempio fornito."
            )
        name = value.strip()
        if name and name not in seen:
            themes.append(name)
            seen.add(name)

    if not themes:
        return None

    # Nella collection esaminata, MongoDB _id è l'IGDB ID del gioco.
    return {"igdb_id": document["_id"], "themes": themes}


def prepare_batch(documents):
    rows = []
    for document in documents:
        row = transform_game_document(document)
        if row is not None:
            rows.append(row)
    return rows


# -----------------------------------------------------------------------------
# Neo4j
# -----------------------------------------------------------------------------
def create_constraints(session):
    session.run(
        """
        CREATE CONSTRAINT theme_name_unique IF NOT EXISTS
        FOR (t:Theme)
        REQUIRE t.name IS UNIQUE
        """
    ).consume()


def import_theme_batch(tx, rows):
    """Crea i Theme e collega i Game già presenti; non fallisce se Game manca."""
    result = tx.run(
        """
        UNWIND $rows AS row
        UNWIND row.themes AS theme_name

        MERGE (t:Theme {name: theme_name})

        WITH row, t
        OPTIONAL MATCH (g:Game {igdb_id: row.igdb_id})
        FOREACH (_ IN CASE WHEN g IS NULL THEN [] ELSE [1] END |
            MERGE (g)-[:HAS_THEME]->(t)
        )

        RETURN
            count(DISTINCT t) AS theme_names_in_batch,
            count(DISTINCT g) AS games_matched
        """,
        rows=rows,
    )
    record = result.single()
    return {
        "theme_names_in_batch": record["theme_names_in_batch"] if record else 0,
        "games_matched": record["games_matched"] if record else 0,
    }


def read_graph_totals(session):
    theme_record = session.run(
        "MATCH (t:Theme) RETURN count(t) AS total"
    ).single()
    relationship_record = session.run(
        "MATCH (:Game)-[r:HAS_THEME]->(:Theme) RETURN count(r) AS total"
    ).single()
    return theme_record["total"], relationship_record["total"]


def main():
    if not NEO4J_PASSWORD:
        raise ValueError("Impostare NEO4J_PASSWORD nel file .env.")
    if BATCH_SIZE <= 0:
        raise ValueError("BATCH_SIZE deve essere maggiore di zero.")

    mongo_client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=10000)
    driver = GraphDatabase.driver(
        NEO4J_URI,
        auth=(NEO4J_USERNAME, NEO4J_PASSWORD),
    )

    processed_documents = 0
    documents_with_themes = 0
    theme_occurrences = 0
    matched_games = 0

    try:
        mongo_client.admin.command("ping")
        collection = mongo_client[MONGO_DB][MONGO_COLLECTION]
        total_documents = collection.count_documents({})
        print(f"Documenti MongoDB in {MONGO_DB}.{MONGO_COLLECTION}: {total_documents:,}")

        driver.verify_connectivity()
        print(f"Connessione Neo4j riuscita. Database: {NEO4J_DATABASE}")

        with driver.session(database=NEO4J_DATABASE) as session:
            create_constraints(session)

            cursor = collection.find(
                {},
                {"_id": 1, "igdb.themes": 1},
            ).batch_size(BATCH_SIZE)

            while True:
                documents = list(islice(cursor, BATCH_SIZE))
                if not documents:
                    break

                rows = prepare_batch(documents)
                processed_documents += len(documents)
                documents_with_themes += len(rows)
                theme_occurrences += sum(len(row["themes"]) for row in rows)

                if rows:
                    stats = session.execute_write(import_theme_batch, rows)
                    matched_games += stats["games_matched"]

                print(
                    f"Elaborati {processed_documents:,}/{total_documents:,} documenti "
                    f"({processed_documents / total_documents * 100:.1f}%)"
                    if total_documents
                    else "Nessun documento da elaborare.",
                    flush=True,
                )

            total_themes, total_relationships = read_graph_totals(session)

        print("\nImportazione completata.")
        print(f"Documenti MongoDB elaborati: {processed_documents:,}")
        print(f"Documenti con almeno un tema: {documents_with_themes:,}")
        print(f"Associazioni tema-gioco lette da MongoDB: {theme_occurrences:,}")
        print(f"Giochi distinti trovati in Neo4j durante l'importazione: {matched_games:,}")
        print(f"Nodi :Theme totali in Neo4j: {total_themes:,}")
        print(f"Relazioni HAS_THEME totali in Neo4j: {total_relationships:,}")
        if matched_games == 0:
            print(
                "\nNota: non è stato trovato alcun nodo :Game. I nodi :Theme sono stati "
                "creati comunque; riesegui questo script dopo l'importazione dei Game "
                "per creare le relazioni HAS_THEME."
            )

    finally:
        driver.close()
        mongo_client.close()


if __name__ == "__main__":
    main()
