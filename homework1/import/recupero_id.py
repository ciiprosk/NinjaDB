
import json
import string
import time
import requests
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
OUTPUT_FILE = SCRIPT_DIR / "categorie_risolte.jsonl"
API_URL = "https://www.speedrun.com/api/v1/games"


def scarica_per_prefisso(session, prefisso, visti, out_f):
    offset = 0
    page_size = 200
    nuove_prefisso = 0

    while True:
        try:
            params = {
                "embed": "categories",
                "max": page_size,
                "offset": offset,
                "orderby": "name.int",
                "direction": "asc",
            }
            if prefisso is not None:
                params["name"] = prefisso

            resp = session.get(API_URL, params=params, timeout=15)

            if resp.status_code in (420, 429):
                print(f"[Rate Limit] Pausa 15s su prefisso '{prefisso}' (offset {offset})...")
                time.sleep(15)
                continue

            resp.raise_for_status()
            giochi = resp.json().get("data", [])

            if not giochi:
                break

            for gioco in giochi:
                categorie = gioco.get("categories", {}).get("data", [])
                for cat in categorie:
                    cid = cat.get("id")
                    if cid and cid not in visti:
                        visti.add(cid)
                        record = {
                            "category_id": cid,
                            "name": cat.get("name"),
                        }
                        out_f.write(json.dumps(record, ensure_ascii=False) + "\n")
                        nuove_prefisso += 1

            out_f.flush()

            if len(giochi) < page_size:
                break

            offset += page_size
            time.sleep(0.62)  # ~95 req/min (sotto il limite di 100 req/min)

        except requests.RequestException as e:
            print(f"[Errore] Prefisso '{prefisso}' offset {offset}: {e}. Riprovo tra 1s...")
            time.sleep(1)

    return nuove_prefisso


def main():
    visti = set()
    # Scansiona tutte le lettere A-Z e le cifre 0-9 per non superare mai offset 10.000
    prefissi = list(string.ascii_lowercase) + list(string.digits)

    print("Avvio scaricamento veloce categorie da Speedrun.com...")
    start = time.time()

    with requests.Session() as session, OUTPUT_FILE.open("w", encoding="utf-8") as out_f:
        for p in prefissi:
            aggiunte = scarica_per_prefisso(session, p, visti, out_f)
            print(f"Prefisso '{p}' completato -> +{aggiunte} categorie (totale: {len(visti)})")

    elapsed = round(time.time() - start, 1)
    print(f"\nFatto in {elapsed}s! Salvate {len(visti)} categorie univoche in '{OUTPUT_FILE}'.")


if __name__ == "__main__":
    main()
