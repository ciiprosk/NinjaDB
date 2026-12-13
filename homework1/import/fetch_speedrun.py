import os
import json
import time
import requests

BASE_URL = "https://www.speedrun.com/api/v1/runs"
OUTPUT_DIR = "./raw_data/speedrun"
TOTAL_PARTS = 280
PAGE_SIZE = 200

os.makedirs(OUTPUT_DIR, exist_ok=True)


def fetch_runs_parts():
    """Scarica 280 pagine (parti) grezze dall'endpoint /runs compatibili con clean_speedruns.py."""
    for part in range(TOTAL_PARTS):
        file_path = os.path.join(OUTPUT_DIR, f"runs_part_{part + 1:03d}.json")

        # Non sovrascrive le parti già presenti
        if os.path.exists(file_path):
            continue

        params = {
            "max": PAGE_SIZE,
            "offset": part * PAGE_SIZE
        }

        while True:
            response = requests.get(BASE_URL, params=params, timeout=15)
            if response.status_code == 200:
                raw_data = response.json()
                with open(file_path, "w", encoding="utf-8") as f:
                    json.dump(raw_data, f, ensure_ascii=False, indent=2)
                print(f"Salvata parte {part + 1}/{TOTAL_PARTS}")
                break
            elif response.status_code == 429:
                print("Rate limit (429). Attesa di 60 secondi...")
                time.sleep(60)
            else:
                print(f"Errore HTTP {response.status_code} alla parte {part + 1}")
                return

        time.sleep(0.7)


if __name__ == "__main__":
    fetch_runs_parts()