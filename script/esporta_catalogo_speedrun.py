#!/usr/bin/env python3
"""Scarica il catalogo giochi di Speedrun.com (ID + nome internazionale).

Output: speedrun_games_catalog.json, pronto per l'import in MongoDB Compass.
Non scarica le run: soltanto il catalogo dei giochi.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BASE_URL = "https://www.speedrun.com/api/v1/games"
PAGE_SIZE = 1000  # bulk mode: massimo documentato per pagina
OUTPUT = Path("speedrun_games_catalog.json")


def fetch_json(url: str, max_attempts: int = 6) -> dict:
    for attempt in range(1, max_attempts + 1):
        request = Request(
            url,
            headers={
                "Accept": "application/json",
                "User-Agent": "NinjaDB-game-catalog-export/1.0",
            },
        )
        try:
            with urlopen(request, timeout=60) as response:
                return json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            # In caso di rate limit o errore temporaneo, riprova rispettando Retry-After.
            if exc.code in (429, 500, 502, 503, 504) and attempt < max_attempts:
                retry_after = exc.headers.get("Retry-After")
                delay = int(retry_after) if retry_after and retry_after.isdigit() else min(2 ** attempt, 30)
                print(f"HTTP {exc.code}; nuovo tentativo tra {delay}s...", file=sys.stderr)
                time.sleep(delay)
                continue
            raise
        except (URLError, TimeoutError) as exc:
            if attempt >= max_attempts:
                raise
            delay = min(2 ** attempt, 30)
            print(f"Connessione temporaneamente fallita ({exc}); riprovo tra {delay}s...", file=sys.stderr)
            time.sleep(delay)
    raise RuntimeError("Numero massimo di tentativi esaurito.")


def main() -> int:
    first_query = urlencode({"_bulk": "yes", "max": PAGE_SIZE})
    next_url: str | None = f"{BASE_URL}?{first_query}"
    documents: list[dict[str, str]] = []
    seen_ids: set[str] = set()
    page = 0

    while next_url:
        page += 1
        payload = fetch_json(next_url)
        rows = payload.get("data", [])
        if not isinstance(rows, list):
            raise RuntimeError("Risposta API non valida: 'data' non è una lista.")

        for game in rows:
            game_id = game.get("id")
            names = game.get("names") or {}
            international_name = names.get("international")
            if isinstance(game_id, str) and game_id and isinstance(international_name, str) and international_name.strip():
                if game_id not in seen_ids:
                    documents.append({"_id": game_id, "name": international_name.strip()})
                    seen_ids.add(game_id)

        pagination = payload.get("pagination") or {}
        links = pagination.get("links") or []
        next_link = next((link.get("uri") for link in links if link.get("rel") == "next"), None)
        next_url = next_link if isinstance(next_link, str) and next_link else None

        print(f"Pagina {page}: ricevuti {len(rows)} giochi; unici raccolti: {len(documents)}")
        if not next_url:
            break
        time.sleep(0.15)

    if not documents:
        raise RuntimeError("L'API non ha restituito alcun gioco: file non creato.")

    with OUTPUT.open("w", encoding="utf-8") as file:
        json.dump(documents, file, ensure_ascii=False, indent=2)

    print("\nEsportazione completata.")
    print(f"Giochi esportati: {len(documents)}")
    print(f"File creato: {OUTPUT.resolve()}")
    print("Campi: _id (ID Speedrun.com), name (nome internazionale)")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:  # messaggio leggibile senza traceback per errori operativi
        print(f"ERRORE: {error}", file=sys.stderr)
        raise SystemExit(1)
