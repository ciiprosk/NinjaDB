
import os
import csv
import time
import re
import unicodedata
import requests

from pymongo import MongoClient


# =====================================================
# CONFIGURAZIONE
# =====================================================
from pathlib import Path
from dotenv import load_dotenv
import os

BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent.parent

load_dotenv(ROOT_DIR / ".env")

MONGO_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017/")

TWITCH_CLIENT_ID = os.getenv("TWITCH_CLIENT_ID")
TWITCH_CLIENT_SECRET = os.getenv("TWITCH_CLIENT_SECRET")

DB_NAME = "ninjaDB"
GAMES_COLLECTION = "games"
MAPPING_COLLECTION = "developer_igdb_mapping"

CSV_OUTPUT = str(BASE_DIR / "developers_igdb_mapping.csv")

IGDB_BASE_URL = "https://api.igdb.com/v4"

# =====================================================
# NORMALIZZAZIONE NOMI
# =====================================================

def normalize_name(name):
    """Normalizza il nome per il confronto."""

    name = unicodedata.normalize("NFKD", name)
    name = "".join(
        c for c in name
        if not unicodedata.combining(c)
    )

    name = name.casefold()

    # Rimuove spazi, punteggiatura e caratteri speciali
    name = re.sub(r"[^a-z0-9]", "", name)

    return name


# =====================================================
# AUTENTICAZIONE TWITCH / IGDB
# =====================================================

def get_access_token():

    url = "https://id.twitch.tv/oauth2/token"

    response = requests.post(
        url,
        params={
            "client_id": TWITCH_CLIENT_ID,
            "client_secret": TWITCH_CLIENT_SECRET,
            "grant_type": "client_credentials"
        },
        timeout=30
    )

    response.raise_for_status()

    return response.json()["access_token"]


# =====================================================
# RICHIESTA IGDB
# =====================================================

def get_game_developers(game_id, headers):

    url = f"{IGDB_BASE_URL}/involved_companies"

    query = f"""
        fields company.id, company.name, developer;
        where game = {int(game_id)} & developer = true;
        limit 50;
    """

    response = requests.post(
        url,
        headers=headers,
        data=query,
        timeout=30
    )

    response.raise_for_status()

    return response.json()


# =====================================================
# MAIN
# =====================================================

def main():

    if not TWITCH_CLIENT_ID or not TWITCH_CLIENT_SECRET:
        raise ValueError(
            "Configura TWITCH_CLIENT_ID e TWITCH_CLIENT_SECRET."
        )

    # Connessione MongoDB
    client = MongoClient(MONGO_URI)

    db = client[DB_NAME]

    games_collection = db[GAMES_COLLECTION]
    mapping_collection = db[MAPPING_COLLECTION]

    # Autenticazione IGDB
    token = get_access_token()

    headers = {
        "Client-ID": TWITCH_CLIENT_ID,
        "Authorization": f"Bearer {token}",
        "Accept": "application/json"
    }

    # Lettura giochi
    games = games_collection.find(
        {"igdb.developers.0": {"$exists": True}},
        {
            "_id": 1,
            "igdb.name": 1,
            "igdb.developers": 1
        }
    )

    results = []

    for game in games:

        game_id = game["_id"]
        game_name = game["igdb"]["name"]

        source_developers = game["igdb"].get(
            "developers", []
        )

        print(f"\nGame: {game_name} ({game_id})")

        try:
            igdb_companies = get_game_developers(
                game_id, headers
            )

        except requests.RequestException as error:
            print(f"Errore IGDB: {error}")
            continue

        # Aziende che IGDB associa al gioco
        candidates = []

        for item in igdb_companies:

            company = item.get("company")

            if not company:
                continue

            candidates.append({
                "igdb_id": company["id"],
                "name": company["name"],
                "normalized": normalize_name(
                    company["name"]
                )
            })

        # Evita richieste troppo ravvicinate
        time.sleep(0.27)

        for source_name in set(source_developers):

            normalized_source = normalize_name(
                source_name
            )

            matches = [
                candidate
                for candidate in candidates
                if candidate["normalized"] == normalized_source
            ]

            if len(matches) == 1:

                match = matches[0]

                status = "matched"
                igdb_id = match["igdb_id"]
                igdb_name = match["name"]

                print(
                    f"  MATCH: {source_name} -> "
                    f"{igdb_name} (ID: {igdb_id})"
                )

            elif len(matches) > 1:

                status = "ambiguous"
                igdb_id = None
                igdb_name = None

                print(
                    f"  AMBIGUOUS: {source_name}"
                )

            else:

                status = "not_found"
                igdb_id = None
                igdb_name = None

                print(
                    f"  NOT FOUND: {source_name}"
                )

            result = {
                "game_id": game_id,
                "game_name": game_name,
                "source_name": source_name,
                "igdb_id": igdb_id,
                "igdb_name": igdb_name,
                "status": status
            }

            results.append(result)

            # Salvataggio in una collection separata
            mapping_collection.update_one(
                {
                    "game_id": game_id,
                    "source_name": source_name
                },
                {
                    "$set": result
                },
                upsert=True
            )

    # Esportazione CSV
    if results:

        with open(
            CSV_OUTPUT,
            "w",
            newline="",
            encoding="utf-8-sig"
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=results[0].keys()
            )

            writer.writeheader()
            writer.writerows(results)

    # Riepilogo
    matched = sum(
        r["status"] == "matched" for r in results
    )

    ambiguous = sum(
        r["status"] == "ambiguous" for r in results
    )

    not_found = sum(
        r["status"] == "not_found" for r in results
    )

    print("\n========== RIEPILOGO ==========")
    print(f"Matched:    {matched}")
    print(f"Ambiguous:  {ambiguous}")
    print(f"Not found:  {not_found}")
    print(f"Totale:     {len(results)}")
    print(f"CSV:        {CSV_OUTPUT}")

    client.close()


if __name__ == "__main__":
    main()
