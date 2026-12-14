#!/usr/bin/env python3
"""
Scraper completo per i giochi Nintendo Switch 2 / 2025-2026:
- Paginazione integrale delle recensioni della critica su Metacritic (offset=0, 10, 20...)
- Gestione intelligente degli slug per le "Nintendo Switch 2 Edition"
- Tentativo opzionale su OpenCritic senza blocchi
"""

import json
import random
import re
import time
import urllib.parse
from pathlib import Path

import requests

INPUT_RECENT = Path("final_data/games_switch2_exclusives.jsonl")
OUT_REVIEWS = Path("final_data/reviews_2026_scraped.jsonl")
OUT_SCORES = Path("final_data/games_2026_scores.jsonl")

BASE_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}


def clean_join_slug(title: str) -> str:
    return re.sub(r"[^a-z0-9]", "", title.lower())


def to_metacritic_slug(title: str) -> str:
    s = title.lower().strip()
    s = re.sub(r"['’:]", "", s)
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return s.strip("-")


def candidate_mc_slugs(title: str) -> list[str]:
    """Genera lo slug primario e, per le Switch 2 Edition, anche gli slug alternativi."""
    primary = to_metacritic_slug(title)
    slugs = [primary]

    # Rimuove eventuali "+ DLC/Extra" o suffissi "Nintendo Switch 2 Edition"
    no_plus = to_metacritic_slug(title.split("+")[0])
    if no_plus and no_plus not in slugs:
        slugs.append(no_plus)

    base_clean = re.sub(
        r"\s*[-:]?\s*nintendo switch 2 edition.*$", "", title, flags=re.IGNORECASE
    ).strip()
    base_slug = to_metacritic_slug(base_clean)
    if base_slug and base_slug not in slugs:
        slugs.append(base_slug)

    return slugs


def polite_sleep(min_s: float = 0.6, max_s: float = 1.2):
    time.sleep(random.uniform(min_s, max_s))


# ==============================================================================
# 1. METACRITIC (Paginazione completa offset=0, 10, 20... + filtro Switch 2)
# ==============================================================================
def fetch_metacritic_all(session: requests.Session, title: str, join_key: str) -> tuple[dict | None, list[dict]]:
    slugs_to_try = candidate_mc_slugs(title)
    is_sw2_edition = "nintendo switch 2 edition" in title.lower()

    for idx, mc_slug in enumerate(slugs_to_try):
        reviews_out = []
        offset = 0
        total_reported = None

        mc_headers = {
            **BASE_HEADERS,
            "Accept": "application/json, text/plain, */*",
            "Referer": f"https://www.metacritic.com/game/{mc_slug}/critic-reviews/",
            "Origin": "https://www.metacritic.com",
        }

        while True:
            api_url = (
                f"https://backend.metacritic.com/reviews/metacritic/critic/games/{mc_slug}/web"
                f"?apiKey=1MOZgmNFxvmljaQR1X9KAij9Mo4xAY3u&offset={offset}&limit=50"
            )
            try:
                r = session.get(api_url, headers=mc_headers, timeout=12)
                if r.status_code != 200:
                    break
                payload = r.json()
                data_block = payload.get("data") or {}
                items = data_block.get("items") or {}
                if not isinstance(items, list):
                    items = []
                if total_reported is None:
                    total_reported = data_block.get("totalResults")

                if not items:
                    break

                for item in items:
                    plat = str(item.get("platform") or "")
                    dt = str(item.get("date") or "")[:10]

                    # Se stiamo facendo fallback sullo slug base di un gioco vecchio (es. Zelda BOTW 2017),
                    # teniamo SOLO le recensioni della versione Nintendo Switch 2 o del 2025/2026!
                    if idx > 0 and is_sw2_edition:
                        if "switch 2" not in plat.lower() and not dt.startswith(("2025", "2026")):
                            continue

                    sc = item.get("score")
                    reviews_out.append({
                        "join_key": join_key,
                        "source": "metacritic_critic",
                        "publication_name": item.get("publicationName"),
                        "author": item.get("author"),
                        "platform": plat or None,
                        "score": int(sc) if isinstance(sc, (int, float)) else None,
                        "quote": item.get("quote"),
                        "date": dt or None,
                    })

                offset += len(items)
                if total_reported is not None and offset >= int(total_reported):
                    break
                if offset >= 200:  # Limite di sicurezza per gioco
                    break
                polite_sleep(0.3, 0.6)

            except Exception:
                break

        if reviews_out:
            valid_scores = [r["score"] for r in reviews_out if r["score"] is not None]
            summary = {
                "metascore": round(sum(valid_scores) / len(valid_scores)) if valid_scores else None,
                "metascore_count": len(reviews_out),
            }
            return summary, reviews_out

    return None, []


# ==============================================================================
# 2. OPENCRITIC (Tentativo silenzioso su endpoint /api/game)
# ==============================================================================
def fetch_opencritic_quiet(session: requests.Session, title: str, join_key: str) -> tuple[dict | None, list[dict]]:
    oc_headers = {
        **BASE_HEADERS,
        "Accept": "application/json",
        "Referer": "https://opencritic.com/",
    }
    try:
        q = urllib.parse.quote(title.strip())
        r = session.get(f"https://api.opencritic.com/api/game/search?criteria={q}", headers=oc_headers, timeout=8)
        if r.status_code != 200:
            return None, []
        results = r.json()
        if not results:
            return None, []
        oc_id = results[0]["id"]
        r_g = session.get(f"https://api.opencritic.com/api/game/{oc_id}", headers=oc_headers, timeout=8)
        if r_g.status_code != 200:
            return None, []
        data = r_g.json()
        score = data.get("topCriticScore")
        summary = None
        if score and score > 0:
            summary = {
                "average_score": round(float(score), 2),
                "reviews_count": int(data.get("numReviews") or 0),
            }
        revs = []
        for rev in data.get("Reviews", []):
            outlet = (rev.get("Outlet") or {}).get("name")
            raw_sc = rev.get("score")
            revs.append({
                "join_key": join_key,
                "source": "opencritic_critic",
                "publication_name": outlet,
                "author": None,
                "platform": "Nintendo Switch 2",
                "score": round(raw_sc) if isinstance(raw_sc, (int, float)) else None,
                "quote": rev.get("snippet"),
                "date": (rev.get("publishedDate") or "")[:10] or None,
            })
        return summary, revs
    except Exception:
        return None, []


# ==============================================================================
# PIPELINE PRINCIPALE
# ==============================================================================
def run_scraper(max_games: int = 200, skip_already_scraped: bool = True):
    if not INPUT_RECENT.exists():
        print(f"❌ File {INPUT_RECENT} non trovato!")
        return

    already_done = set()
    if skip_already_scraped and OUT_SCORES.exists():
        with OUT_SCORES.open("r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    already_done.add(json.loads(line)["join_key"])

    session = requests.Session()
    processed = 0
    total_reviews = 0

    with (
        INPUT_RECENT.open("r", encoding="utf-8") as f_in,
        OUT_SCORES.open("a", encoding="utf-8") as f_scores,
        OUT_REVIEWS.open("a", encoding="utf-8") as f_revs,
    ):
        for line in f_in:
            if processed >= max_games:
                break
            line = line.strip()
            if not line:
                continue

            doc = json.loads(line)
            title = doc.get("name")
            if not title:
                continue

            slug = clean_join_slug(title)
            yr = doc.get("_extracted_year")
            join_key = f"{slug}_{yr}" if yr else slug
            if join_key in already_done:
                continue

            mc_summary, mc_revs = fetch_metacritic_all(session, title, join_key)
            oc_summary, oc_revs = fetch_opencritic_quiet(session, title, join_key)
            polite_sleep(0.6, 1.2)

            all_revs = mc_revs + oc_revs
            for rev in all_revs:
                f_revs.write(json.dumps(rev, ensure_ascii=False) + "\n")
            total_reviews += len(all_revs)

            score_doc = {
                "join_key": join_key,
                "title": title,
                "metacritic": mc_summary,
                "opencritic": oc_summary,
            }
            f_scores.write(json.dumps(score_doc, ensure_ascii=False) + "\n")
            already_done.add(join_key)
            processed += 1

            print(
                f"[{processed}] {title} ({join_key}) -> "
                f"Metacritic: {len(mc_revs)} rec. | OpenCritic: {len(oc_revs)} rec."
            )

    print(f"\n✅ Completato! Processati {processed} giochi, salvate {total_reviews} nuove recensioni.")


if __name__ == "__main__":
    run_scraper(max_games=200)
