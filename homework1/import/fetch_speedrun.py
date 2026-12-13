import os
import json
import time
import requests

BASE_URL = "https://www.speedrun.com/api/v1"
OUTPUT_DIR = "data/raw/speedruns"
TARGET_GAMES = 280  # Numero totale di giochi/file JSON da scaricare
PAGE_SIZE = 20      # Paginazione standard API Speedrun.com (14 pagine = 280 giochi)

os.makedirs(OUTPUT_DIR, exist_ok=True)


def fetch_with_retry(url, params=None):
    """Esegue una richiesta GET gestendo il rate-limit (HTTP 429) di Speedrun.com."""
    while True:
        response = requests.get(url, params=params, timeout=15)
        if response.status_code == 200:
            return response.json()
        elif response.status_code == 429:
            print("Rate limit raggiunto (429). Attesa di 60 secondi...")
            time.sleep(60)
        else:
            print(f"Errore HTTP {response.status_code} su {url}")
            return None


def get_games_list(limit):
    """Recupera l'elenco dei giochi paginando fino al raggiungimento del target."""
    games = []
    offset = 0

    while len(games) < limit:
        params = {
            "max": min(PAGE_SIZE, limit - len(games)),
            "offset": offset,
            "embed": "genres,platforms,developers,publishers"
        }
        data = fetch_with_retry(f"{BASE_URL}/games", params=params)
        if not data or not data.get("data"):
            break

        games.extend(data["data"])
        offset += PAGE_SIZE
        print(f"Raccolti {len(games)}/{limit} giochi...")
        time.sleep(0.7)  # Rispetta il limite di ~100 richieste/minuto

    return games[:limit]


def download_runs_for_game(game):
    """Scarica le speedrun verificate di un singolo gioco e salva il JSON grezzo."""
    game_id = game["id"]
    game_abbr = game.get("abbreviation", game_id)
    file_path = os.path.join(OUTPUT_DIR, f"{game_abbr}.json")

    # Salta se il file esiste già (utile per riprendere download interrotti)
    if os.path.exists(file_path):
        return

    runs_params = {
        "game": game_id,
        "status": "verified",
        "max": 200,
        "embed": "players,category,platform"
    }
    runs_data = fetch_with_retry(f"{BASE_URL}/runs", params=runs_params)

    raw_payload = {
        "game": game,
        "runs": runs_data.get("data", []) if runs_data else []
    }

    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(raw_payload, f, ensure_ascii=False, indent=2)


def main():
    print(f"Avvio estrazione di {TARGET_GAMES} giochi da Speedrun.com...")
    games = get_games_list(TARGET_GAMES)

    for idx, game in enumerate(games, start=1):
        name = game.get("names", {}).get("international", game["id"])
        print(f"[{idx}/{len(games)}] Scaricamento run per: {name}")
        download_runs_for_game(game)
        time.sleep(0.7)

    print(f"Completato. File salvati in: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
