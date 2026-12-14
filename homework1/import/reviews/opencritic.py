#!/usr/bin/env python3
"""
Scraper definitivo per OpenCritic basato su Playwright (Chromium headless).
Simula una navigazione reale per bypassare Cloudflare/WAF e intercetta
le risposte JSON dirette dalle API interne di OpenCritic.
"""

import json
import random
import re
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

INPUT_FILE = Path("final_data/games_switch2_exclusives.jsonl")
OUT_REVIEWS = Path("final_data/opencritic_reviews_2026.jsonl")
OUT_SCORES = Path("final_data/opencritic_scores_2026.jsonl")


def clean_join_slug(title: str) -> str:
    return re.sub(r"[^a-z0-9]", "", title.lower())


def polite_sleep(min_s: float = 1.5, max_s: float = 3.0):
    time.sleep(random.uniform(min_s, max_s))


def run_playwright_scraper(max_games: int = 120, skip_done: bool = True):
    if not INPUT_FILE.exists():
        print(f"❌ File {INPUT_FILE} non trovato!")
        return

    already_done = set()
    if skip_done and OUT_SCORES.exists():
        with OUT_SCORES.open("r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    already_done.add(json.loads(line)["join_key"])

    with sync_playwright() as p:
        # Avvia Chromium in modalità headless con parametri anti-rilevamento
        browser = p.chromium.launch(
            headless=True,
            args=["--disable-blink-features=AutomationControlled"]
        )
        context = browser.new_context(
            user_agent=(
                "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
            ),
            viewport={"width": 1280, "height": 800},
            locale="en-US"
        )
        page = context.new_page()

        # Carica la homepage una volta per inizializzare i cookie di sessione
        print("🌐 Inizializzazione sessione su OpenCritic...")
        page.goto("https://opencritic.com/", wait_until="domcontentloaded", timeout=30000)
        polite_sleep(2.0, 3.5)

        processed = 0
        total_revs = 0

        with (
            INPUT_FILE.open("r", encoding="utf-8") as f_in,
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

                summary = None
                revs_out = []

                try:
                    # 1. Esegue la fetch direttamente dal contesto JS del browser (con cookie/token validi)
                    search_res = page.evaluate(
                        """async (query) => {
                            const res = await fetch(`https://api.opencritic.com/api/meta/search?criteria=${encodeURIComponent(query)}`, {
                                headers: { 'Accept': 'application/json' }
                            });
                            if (!res.ok) return null;
                            return await res.json();
                        }""",
                        title.strip()
                    )

                    if isinstance(search_res, list) and search_res:
                        games_only = [x for x in search_res if x.get("relation", "game") == "game"]
                        target_slug = clean_join_slug(title)
                        match = next(
                            (x for x in games_only if clean_join_slug(x.get("name", "")) == target_slug),
                            games_only[0] if games_only and games_only[0].get("dist", 1) < 0.35 else None
                        )

                        if match:
                            oc_id = match["id"]
                            polite_sleep(0.5, 1.0)

                            # 2. Scarica scheda gioco e recensioni paginate tramite fetch nel browser
                            game_data = page.evaluate(
                                """async (id) => {
                                    const gRes = await fetch(`https://api.opencritic.com/api/game/${id}`);
                                    const game = gRes.ok ? await gRes.json() : null;
                                    
                                    let allReviews = [];
                                    for (let skip = 0; skip <= 120; skip += 20) {
                                        const rRes = await fetch(`https://api.opencritic.com/api/review/game/${id}?skip=${skip}&sort=score`);
                                        if (!rRes.ok) break;
                                        const batch = await rRes.json();
                                        if (!Array.isArray(batch) || batch.length === 0) break;
                                        allReviews = allReviews.concat(batch);
                                        if (batch.length < 20) break;
                                    }
                                    return { game, reviews: allReviews };
                                }""",
                                oc_id
                            )

                            g_info = game_data.get("game")
                            if g_info and (g_info.get("topCriticScore") or 0) > 0:
                                summary = {
                                    "average_score": round(float(g_info["topCriticScore"]), 2),
                                    "reviews_count": int(g_info.get("numReviews") or 0),
                                    "percent_recommended": round(float(g_info.get("percentRecommended") or 0), 2),
                                    "tier": g_info.get("tier")
                                }

                            for rev in game_data.get("reviews", []):
                                outlet = (rev.get("Outlet") or {}).get("name")
                                authors = [
                                    a.get("name") for a in rev.get("Authors", [])
                                    if isinstance(a, dict) and a.get("name")
                                ]
                                plats = [
                                    pl.get("shortName") or pl.get("name") for pl in rev.get("Platforms", [])
                                    if isinstance(pl, dict)
                                ]
                                raw_sc = rev.get("score")

                                revs_out.append({
                                    "join_key": join_key,
                                    "source": "opencritic_critic",
                                    "publication_name": outlet,
                                    "author": ", ".join(authors) if authors else None,
                                    "platform": ", ".join(filter(None, plats)) if plats else None,
                                    "score": round(raw_sc) if isinstance(raw_sc, (int, float)) else None,
                                    "quote": rev.get("snippet"),
                                    "date": (rev.get("publishedDate") or "")[:10] or None
                                })

                except Exception as e:
                    print(f"    [Errore browser su '{title}']: {e}")

                for r in revs_out:
                    f_revs.write(json.dumps(r, ensure_ascii=False) + "\n")
                total_revs += len(revs_out)

                score_doc = {
                    "join_key": join_key,
                    "title": title,
                    "opencritic": summary
                }
                f_scores.write(json.dumps(score_doc, ensure_ascii=False) + "\n")
                already_done.add(join_key)
                processed += 1

                print(f"[{processed}/{max_games}] {title} ({join_key}) -> OpenCritic: {len(revs_out)} rec.")
                polite_sleep(1.2, 2.2)

        browser.close()
    print(f"\n✅ Completato! Processati {processed} giochi, salvate {total_revs} recensioni OpenCritic.")


if __name__ == "__main__":
    run_playwright_scraper(max_games=120)#!/usr/bin/env python3
    """
    Scraper definitivo per OpenCritic basato su Playwright (Chromium headless).
    Simula una navigazione reale per bypassare Cloudflare/WAF e intercetta
    le risposte JSON dirette dalle API interne di OpenCritic.
    """
    
    import json
    import random
    import re
    import time
    from pathlib import Path
    from playwright.sync_api import sync_playwright
    
    INPUT_FILE = Path("final_data/games_switch2_exclusives.jsonl")
    OUT_REVIEWS = Path("final_data/opencritic_reviews_2026.jsonl")
    OUT_SCORES = Path("final_data/opencritic_scores_2026.jsonl")
    
    
    def clean_join_slug(title: str) -> str:
        return re.sub(r"[^a-z0-9]", "", title.lower())
    
    
    def polite_sleep(min_s: float = 1.5, max_s: float = 3.0):
        time.sleep(random.uniform(min_s, max_s))
    
    
    def run_playwright_scraper(max_games: int = 120, skip_done: bool = True):
        if not INPUT_FILE.exists():
            print(f"❌ File {INPUT_FILE} non trovato!")
            return
    
        already_done = set()
        if skip_done and OUT_SCORES.exists():
            with OUT_SCORES.open("r", encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        already_done.add(json.loads(line)["join_key"])
    
        with sync_playwright() as p:
            # Avvia Chromium in modalità headless con parametri anti-rilevamento
            browser = p.chromium.launch(
                headless=True,
                args=["--disable-blink-features=AutomationControlled"]
            )
            context = browser.new_context(
                user_agent=(
                    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
                ),
                viewport={"width": 1280, "height": 800},
                locale="en-US"
            )
            page = context.new_page()
    
            # Carica la homepage una volta per inizializzare i cookie di sessione
            print("🌐 Inizializzazione sessione su OpenCritic...")
            page.goto("https://opencritic.com/", wait_until="domcontentloaded", timeout=30000)
            polite_sleep(2.0, 3.5)
    
            processed = 0
            total_revs = 0
    
            with (
                INPUT_FILE.open("r", encoding="utf-8") as f_in,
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
    
                    summary = None
                    revs_out = []
    
                    try:
                        # 1. Esegue la fetch direttamente dal contesto JS del browser (con cookie/token validi)
                        search_res = page.evaluate(
                            """async (query) => {
                                const res = await fetch(`https://api.opencritic.com/api/meta/search?criteria=${encodeURIComponent(query)}`, {
                                    headers: { 'Accept': 'application/json' }
                                });
                                if (!res.ok) return null;
                                return await res.json();
                            }""",
                            title.strip()
                        )
    
                        if isinstance(search_res, list) and search_res:
                            games_only = [x for x in search_res if x.get("relation", "game") == "game"]
                            target_slug = clean_join_slug(title)
                            match = next(
                                (x for x in games_only if clean_join_slug(x.get("name", "")) == target_slug),
                                games_only[0] if games_only and games_only[0].get("dist", 1) < 0.35 else None
                            )
    
                            if match:
                                oc_id = match["id"]
                                polite_sleep(0.5, 1.0)
    
                                # 2. Scarica scheda gioco e recensioni paginate tramite fetch nel browser
                                game_data = page.evaluate(
                                    """async (id) => {
                                        const gRes = await fetch(`https://api.opencritic.com/api/game/${id}`);
                                        const game = gRes.ok ? await gRes.json() : null;
                                        
                                        let allReviews = [];
                                        for (let skip = 0; skip <= 120; skip += 20) {
                                            const rRes = await fetch(`https://api.opencritic.com/api/review/game/${id}?skip=${skip}&sort=score`);
                                            if (!rRes.ok) break;
                                            const batch = await rRes.json();
                                            if (!Array.isArray(batch) || batch.length === 0) break;
                                            allReviews = allReviews.concat(batch);
                                            if (batch.length < 20) break;
                                        }
                                        return { game, reviews: allReviews };
                                    }""",
                                    oc_id
                                )
    
                                g_info = game_data.get("game")
                                if g_info and (g_info.get("topCriticScore") or 0) > 0:
                                    summary = {
                                        "average_score": round(float(g_info["topCriticScore"]), 2),
                                        "reviews_count": int(g_info.get("numReviews") or 0),
                                        "percent_recommended": round(float(g_info.get("percentRecommended") or 0), 2),
                                        "tier": g_info.get("tier")
                                    }
    
                                for rev in game_data.get("reviews", []):
                                    outlet = (rev.get("Outlet") or {}).get("name")
                                    authors = [
                                        a.get("name") for a in rev.get("Authors", [])
                                        if isinstance(a, dict) and a.get("name")
                                    ]
                                    plats = [
                                        pl.get("shortName") or pl.get("name") for pl in rev.get("Platforms", [])
                                        if isinstance(pl, dict)
                                    ]
                                    raw_sc = rev.get("score")
    
                                    revs_out.append({
                                        "join_key": join_key,
                                        "source": "opencritic_critic",
                                        "publication_name": outlet,
                                        "author": ", ".join(authors) if authors else None,
                                        "platform": ", ".join(filter(None, plats)) if plats else None,
                                        "score": round(raw_sc) if isinstance(raw_sc, (int, float)) else None,
                                        "quote": rev.get("snippet"),
                                        "date": (rev.get("publishedDate") or "")[:10] or None
                                    })
    
                    except Exception as e:
                        print(f"    [Errore browser su '{title}']: {e}")
    
                    for r in revs_out:
                        f_revs.write(json.dumps(r, ensure_ascii=False) + "\n")
                    total_revs += len(revs_out)
    
                    score_doc = {
                        "join_key": join_key,
                        "title": title,
                        "opencritic": summary
                    }
                    f_scores.write(json.dumps(score_doc, ensure_ascii=False) + "\n")
                    already_done.add(join_key)
                    processed += 1
    
                    print(f"[{processed}/{max_games}] {title} ({join_key}) -> OpenCritic: {len(revs_out)} rec.")
                    polite_sleep(1.2, 2.2)
    
            browser.close()
        print(f"\n✅ Completato! Processati {processed} giochi, salvate {total_revs} recensioni OpenCritic.")
    
    
    if __name__ == "__main__":
        run_playwright_scraper(max_games=120)
