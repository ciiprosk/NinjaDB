import json
import time
import requests
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
OUTPUT_FILE = SCRIPT_DIR / "categorie_risolte.jsonl"
API_URL = "https://www.speedrun.com/api/v1/games"


def main():
    visti = set()
    offset = 0
    page_size = 200  # massimo consentito dall'API di Speedrun.com

    print("Scaricamento categorie direttamente dall'API di Speedrun.com...")

    with requests.Session() as session, OUTPUT_FILE.open("w", encoding="utf-8") as out_f:
        while True:
            try:
                resp = session.get(
                    API_URL,
                    params={"embed": "categories", "max": page_size, "offset": offset},
                    timeout=15
                )

                if resp.status_code in (420, 429):
                    print(f"[Rate Limit] Pausa 15s all'offset {offset}...")
                    time.sleep(15)
                    continue

                resp.raise_for_status()
                payload = resp.json()
                giochi = payload.get("data", [])

                if not giochi:
                    break

                nuove = 0
                for gioco in giochi:
                    categorie = gioco.get("categories", {}).get("data", [])
                    for cat in categorie:
                        cid = cat.get("id")
                        if cid and cid not in visti:
                            visti.add(cid)
                            record = {
                                "category_id": cid,
                                "name": cat.get("name")
                            }
                            out_f.write(json.dumps(record, ensure_ascii=False) + "\n")
                            nuove += 1

                out_f.flush()
                print(f"Offset {offset} -> +{nuove} categorie (totale: {len(visti)})")

                if len(giochi) < page_size:
                    break

                offset += page_size
                time.sleep(0.65)

            except requests.RequestException as e:
                print(f"[Errore] Offset {offset}: {e}. Riprovo tra 1 secondo...")
                time.sleep(1)

    print(f"\nCompletato! Salvate {len(visti)} categorie univoche in '{OUTPUT_FILE}'.")


if __name__ == "__main__":
    main()
