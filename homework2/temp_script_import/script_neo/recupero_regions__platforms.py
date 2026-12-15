
import json
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed
from time import sleep

# =====================================
# CONFIGURAZIONE
# =====================================

API = "https://www.speedrun.com/api/v1"
INPUT_FILE = "speedrun_ids.json"

MAX_WORKERS = 5
MAX_RETRIES = 5

HEADERS = {
    "User-Agent": "NinjaDB-Data-Recovery/1.0"
}

# =====================================
# CARICAMENTO ID
# =====================================

with open(INPUT_FILE, "r", encoding="utf-8") as f:
    ids = json.load(f)

regions_ids = ids["regions"]
platforms_ids = ids["platforms"]

print(f"Regioni da recuperare: {len(regions_ids)}")
print(f"Piattaforme da recuperare: {len(platforms_ids)}")


# =====================================
# RECUPERO SINGOLA RISORSA
# =====================================

def fetch(resource, item_id):

    url = f"{API}/{resource}/{item_id}"

    for attempt in range(MAX_RETRIES):

        try:
            response = requests.get(
                url,
                headers=HEADERS,
                timeout=20
            )

            if response.status_code == 404:
                return item_id, None

            if response.status_code == 429:
                wait = int(response.headers.get("Retry-After", 5))
                sleep(wait + 1)
                continue

            response.raise_for_status()

            data = response.json()["data"]

            return item_id, data["name"]

        except (requests.RequestException, ValueError, KeyError, TypeError):
            if attempt == MAX_RETRIES - 1:
                return item_id, None

            sleep(2 ** attempt)

    return item_id, None


# =====================================
# RECUPERO MULTITHREAD
# =====================================

def fetch_all(resource, item_ids):

    results = {}
    failed = []

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:

        futures = {
            executor.submit(fetch, resource, item_id): item_id
            for item_id in item_ids
        }

        for index, future in enumerate(as_completed(futures), 1):

            item_id, name = future.result()

            if name:
                results[item_id] = name
            else:
                failed.append(item_id)

            print(
                f"\r{resource}: {index}/{len(item_ids)} "
                f"| Recuperati: {len(results)} "
                f"| Falliti: {len(failed)}",
                end="",
                flush=True
            )

    print()

    return results, failed


# =====================================
# REGIONI
# =====================================

print("\n--- Recupero regioni ---")

regions, failed_regions = fetch_all(
    "regions",
    regions_ids
)

# =====================================
# PIATTAFORME
# =====================================

print("\n--- Recupero piattaforme ---")

platforms, failed_platforms = fetch_all(
    "platforms",
    platforms_ids
)

# =====================================
# SALVATAGGIO JSON
# =====================================

with open("regions.json", "w", encoding="utf-8") as f:
    json.dump(regions, f, indent=2, ensure_ascii=False)

with open("platforms.json", "w", encoding="utf-8") as f:
    json.dump(platforms, f, indent=2, ensure_ascii=False)

with open("failed_ids.json", "w", encoding="utf-8") as f:
    json.dump({
        "regions": failed_regions,
        "platforms": failed_platforms
    }, f, indent=2, ensure_ascii=False)


# =====================================
# RIEPILOGO
# =====================================

print("\n========== COMPLETATO ==========")

print(f"Regioni: {len(regions)}/{len(regions_ids)}")
print(f"Piattaforme: {len(platforms)}/{len(platforms_ids)}")

print(f"Regioni fallite: {len(failed_regions)}")
print(f"Piattaforme fallite: {len(failed_platforms)}")

print("\nFile generati:")
print("- regions.json")
print("- platforms.json")
print("- failed_ids.json")
