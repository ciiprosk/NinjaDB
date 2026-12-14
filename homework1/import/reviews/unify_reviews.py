#!/usr/bin/env python3
"""
Unisce final_data/opencritic_reviews.json e final_data/steam_reviews.json
in un'unica collezione polimorfica final_data/reviews.json.
"""

import json
from pathlib import Path

FINAL_DIR = Path("final_data")


def load_json(path: Path) -> list[dict]:
    if not path.exists():
        print(f"⚠ File non trovato: {path}")
        return []
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def unify_reviews():
    opencritic = load_json(FINAL_DIR / "opencritic_reviews.json")
    steam = load_json(FINAL_DIR / "steam_reviews.json")

    unified = []

    for rev in opencritic:
        unified.append({
            "join_key": rev.get("join_key"),
            "source": "opencritic",
            "publication_name": rev.get("publication_name"),
            "author": rev.get("author"),
            "platform": rev.get("platform"),
            "score": rev.get("score"),
            "quote": rev.get("quote"),
            "date": rev.get("date"),
        })

    for srev in steam:
        unified.append({
            "join_key": srev.get("join_key"),
            "source": "steam",
            "voted_up": srev.get("voted_up"),
            "review_text": srev.get("review_text"),
            "playtime_forever_hours": srev.get("playtime_forever_hours"),
        })

    out_path = FINAL_DIR / "reviews.json"
    with out_path.open("w", encoding="utf-8") as f:
        json.dump(unified, f, ensure_ascii=False, indent=2)

    print(f"✅ Creato {out_path} ({len(unified)} recensioni totali: {len(opencritic)} OpenCritic + {len(steam)} Steam)")


if __name__ == "__main__":
    unify_reviews()