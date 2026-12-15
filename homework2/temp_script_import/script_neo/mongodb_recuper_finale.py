
import os
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed
from pymongo import MongoClient, UpdateMany

# ==========================================
# CONFIGURAZIONE MONGODB
# ==========================================

MONGO_URI = os.getenv(
    "MONGO_URI",
    "mongodb://localhost:27017/"
)

DB_NAME = "ninjaDB"
COLLECTION_NAME = "speedruns"

# ==========================================
# CONFIGURAZIONE API
# ==========================================

BASE_URL = "https://www.speedrun.com/api/v1"

HEADERS = {
    "User-Agent": "SpeedrunDataCollector/1.0"
}

MAX_WORKERS = 3

# ==========================================
# CONNESSIONE MONGODB
# ==========================================

client = MongoClient(MONGO_URI)
db = client[DB_NAME]
collection = db[COLLECTION_NAME]

# ==========================================
# ESTRAZIONE ID UNIVOCI
# ==========================================

platform_ids = collection.distinct("platform_id")
region_ids = collection.distinct("region_id")

platform_ids = [str(x) for x in platform_ids if x]
region_ids = [str(x) for x in region_ids if x]

print("Piattaforme trovate:", len(platform_ids))
print("Regioni trovate:", len(region_ids))

# ==========================================
# FUNZIONE RECUPERO API
# ==========================================

def recupera_nome(tipo, elemento_id):

    url = f"{BASE_URL}/{tipo}/{elemento_id}"

    for tentativo in range(4):
        try:
            response = requests.get(
                url,
                headers=HEADERS,
                timeout=30
            )

            if response.status_code == 429:
                attesa = int(
                    response.headers.get("Retry-After", 60)
                )
                print(f"Rate limit: attendo {attesa}s")
                import time
                time.sleep(attesa)
                continue

            response.raise_for_status()

            data = response.json()["data"]

            if tipo == "users":
                return elemento_id, data["names"]["international"]

            return elemento_id, data["name"]

        except Exception as e:
            if tentativo == 3:
                print(f"Errore {tipo} {elemento_id}: {e}")
                return elemento_id, None

            import time
            time.sleep(2 * (tentativo + 1))

    return elemento_id, None


# ==========================================
# RECUPERO NOMI PIATTAFORME E REGIONI
# ==========================================

def recupera_tutti(tipo, ids):

    risultati = {}

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:

        futures = [
            executor.submit(recupera_nome, tipo, elemento_id)
            for elemento_id in ids
        ]

        for future in as_completed(futures):
            elemento_id, nome = future.result()

            if nome:
                risultati[elemento_id] = nome

    return risultati


print("\nRecupero piattaforme...")
platforms = recupera_tutti("platforms", platform_ids)

print("\nRecupero regioni...")
regions = recupera_tutti("regions", region_ids)

# ==========================================
# SALVATAGGIO MAPPATURE JSON
# ==========================================

import json

with open("platforms.json", "w", encoding="utf-8") as f:
    json.dump(platforms, f, ensure_ascii=False, indent=2)

with open("regions.json", "w", encoding="utf-8") as f:
    json.dump(regions, f, ensure_ascii=False, indent=2)

# ==========================================
# ASSOCIAZIONE NOMI AI RECORD MONGODB
# ==========================================

print("\nAggiornamento MongoDB...")

operazioni = []

for platform_id, platform_name in platforms.items():

    operazioni.append(
        UpdateMany(
            {"platform_id": platform_id},
            {"$set": {"platform_name": platform_name}}
        )
    )

for region_id, region_name in regions.items():

    operazioni.append(
        UpdateMany(
            {"region_id": region_id},
            {"$set": {"region_name": region_name}}
        )
    )

if operazioni:
    risultato = collection.bulk_write(
        operazioni,
        ordered=False
    )

    print("Documenti modificati:", risultato.modified_count)

# ==========================================
# RIEPILOGO
# ==========================================

print("\n========== COMPLETATO ==========")
print("Piattaforme recuperate:", len(platforms))
print("Regioni recuperate:", len(regions))
print("Piattaforme non recuperate:", len(platform_ids) - len(platforms))
print("Regioni non recuperate:", len(region_ids) - len(regions))

client.close()
