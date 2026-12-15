
import json
import requests
import time

API = "https://www.speedrun.com/api/v1/users/"

with open("speedrun_ids.json", encoding="utf-8") as f:
    ids = json.load(f)["players"][:100]

session = requests.Session()
session.headers.update({
    "User-Agent": "NinjaDB-Player-Recovery/1.0"
})

success = 0
failed = 0

start = time.time()

for i, player_id in enumerate(ids, 1):
    try:
        r = session.get(API + player_id, timeout=20)

        if r.status_code == 200:
            user = r.json()["data"]
            name = user.get("names", {}).get("international")
            success += 1
        else:
            failed += 1
            name = None

        print(f"\r{i}/100 | OK: {success} | Errori: {failed}", end="")

    except requests.RequestException:
        failed += 1
        name = None

    time.sleep(0.7)

elapsed = time.time() - start

print(f"\n\nCompletati: {success}")
print(f"Errori: {failed}")
print(f"Tempo: {elapsed:.2f} secondi")
print(f"Media: {elapsed / 100:.2f} secondi per richiesta")
