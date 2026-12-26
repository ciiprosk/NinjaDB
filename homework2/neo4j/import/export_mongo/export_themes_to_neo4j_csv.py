#!/usr/bin/env python3
"""Esporta temi IGDB da MongoDB in due CSV adatti all'importazione Neo4j.

Output:
  - neo4j_themes_v1.csv: un record per ogni tema distinto (nodo :Theme)
  - neo4j_game_themes_v1.csv: una riga per ogni associazione Game-Theme

Il gioco viene identificato tramite il campo MongoDB _id, corrispondente
all'igdb_id usato nel modello Neo4j.
"""

import csv
import os
from pathlib import Path

from dotenv import load_dotenv
from pymongo import MongoClient


BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent.parent
load_dotenv(ROOT_DIR / ".env")


MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
MONGO_DB = os.getenv("MONGO_DB", "ninjaDB")
MONGO_COLLECTION = os.getenv("MONGO_COLLECTION", "games")

THEMES_CSV = BASE_DIR / "neo4j_themes_v1.csv"
GAME_THEMES_CSV = BASE_DIR / "neo4j_game_themes_v1.csv"


def main() -> None:
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=10000)
    unique_themes: set[str] = set()
    games_read = 0
    games_without_themes = 0
    relationship_rows = 0

    try:
        client.admin.command("ping")
        collection = client[MONGO_DB][MONGO_COLLECTION]

        projection = {
            "_id": 1,
            "igdb.name": 1,
            "igdb.themes": 1,
        }

        print(f"Lettura da MongoDB: {MONGO_DB}.{MONGO_COLLECTION}")

        with GAME_THEMES_CSV.open("w", encoding="utf-8", newline="") as csv_file:
            fieldnames = ["igdb_id", "game_name", "theme_name"]
            writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
            writer.writeheader()

            cursor = collection.find({}, projection).batch_size(2000)
            for doc in cursor:
                games_read += 1
                igdb_id = doc.get("_id")
                igdb = doc.get("igdb") or {}
                game_name = (igdb.get("name") or "").strip()
                raw_themes = igdb.get("themes") or []

                if igdb_id is None:
                    raise ValueError(
                        f"Documento senza _id alla posizione {games_read}; "
                        "impossibile creare la corrispondenza Game-Theme."
                    )

                if not isinstance(raw_themes, list):
                    raise ValueError(
                        f"Il campo igdb.themes del gioco {igdb_id!r} non è un array."
                    )

                # Evita associazioni duplicate se un tema compare più volte
                # nello stesso array del documento.
                themes_for_game = {
                    value.strip()
                    for value in raw_themes
                    if isinstance(value, str) and value.strip()
                }

                if not themes_for_game:
                    games_without_themes += 1
                    continue

                for theme_name in sorted(themes_for_game):
                    unique_themes.add(theme_name)
                    writer.writerow({
                        "igdb_id": igdb_id,
                        "game_name": game_name,
                        "theme_name": theme_name,
                    })
                    relationship_rows += 1

                if games_read % 50000 == 0:
                    print(
                        f"Giochi letti: {games_read:,} | "
                        f"associazioni Game-Theme: {relationship_rows:,} | "
                        f"temi distinti: {len(unique_themes):,}",
                        flush=True,
                    )

        with THEMES_CSV.open("w", encoding="utf-8", newline="") as csv_file:
            writer = csv.DictWriter(csv_file, fieldnames=["name"])
            writer.writeheader()
            for theme_name in sorted(unique_themes, key=str.casefold):
                writer.writerow({"name": theme_name})

        print("\nEsportazione completata.")
        print(f"Giochi letti: {games_read:,}")
        print(f"Giochi senza temi: {games_without_themes:,}")
        print(f"Temi distinti: {len(unique_themes):,}")
        print(f"Associazioni Game-Theme: {relationship_rows:,}")
        print(f"CSV nodi Theme: {THEMES_CSV}")
        print(f"CSV relazioni Game-Theme: {GAME_THEMES_CSV}")

    finally:
        client.close()


if __name__ == "__main__":
    main()
