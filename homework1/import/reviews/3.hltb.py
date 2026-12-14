#!/usr/bin/env python3
"""
Genera un JSONL con SOLO i giochi nuovi da games_master.json
che non sono già presenti in hltb_data.csv (match per name_norm).
"""

import json
import re
import time
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from howlongtobeatpy import HowLongToBeat

# -------------------- Config --------------------
KAGGLE_CSV    = Path('data/hltb/hltb_data.csv')
IGDB_JSON     = Path('data/raw/games_master.json')
OUTPUT_JSONL  = Path('data/hltb/games_new_only.jsonl')

TODAY         = datetime.now(timezone.utc)
DELAY         = 0.5
MAX_RETRY     = 3
SIMILARITY    = 0.7


# -------------------- Normalizzazione --------------------
def normalize_title(s: str) -> str:
    if not s:
        return ''
    s = unicodedata.normalize('NFKD', s)
    s = ''.join(c for c in s if not unicodedata.combining(c))
    s = s.lower()
    s = re.sub(r'\([^)]*\d{4}[^)]*\)', ' ', s)
    s = re.sub(r'[^a-z0-9\s]', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()


def parse_date(s):
    if not s:
        return None
    try:
        return datetime.fromisoformat(str(s).replace('Z', '+00:00'))
    except (ValueError, TypeError):
        return None


def to_iso(dt):
    if not dt:
        return None
    return dt.isoformat(timespec='seconds').replace('+00:00', 'Z')


# -------------------- HLTB --------------------
def api_entry_to_hltb(entry) -> dict:
    return {
        'main_story_hours':    entry.main_story,
        'main_extra_hours':    entry.main_extra,
        'completionist_hours': entry.completionist,
        'all_styles_hours':    getattr(entry, 'all_styles', None),
        'coop_hours':          getattr(entry, 'coop',   None),
        'versus_hours':        getattr(entry, 'versus', None),
    }


def search_with_retry(hltb, title):
    errore = None
    for tentativo in range(MAX_RETRY):
        try:
            return hltb.search(title), None
        except Exception as e:
            errore = str(e)
            time.sleep(2 ** tentativo)
    return None, errore


# -------------------- Main --------------------
def main():
    # ---------- 1. Leggi i nomi dal CSV ----------
    print(f"Carico {KAGGLE_CSV}...")
    df = pd.read_csv(KAGGLE_CSV, low_memory=False, usecols=['game_game_name'])
    existing = {
        normalize_title(str(n))
        for n in df['game_game_name'].dropna()
    }
    print(f"  → {len(existing)} giochi già presenti nel CSV")

    # ---------- 2. Carica IGDB ----------
    print(f"\nCarico {IGDB_JSON}...")
    with IGDB_JSON.open('r', encoding='utf-8') as f:
        games = json.load(f)
    print(f"  → {len(games)} giochi IGDB")

    # ---------- 3. Filtra e arricchisci solo i nuovi ----------
    hltb = HowLongToBeat(SIMILARITY, input_auto_filter_times=True)
    stats = {'new_api': 0, 'new_future': 0, 'new_not_found': 0, 'skipped': 0}

    with OUTPUT_JSONL.open('w', encoding='utf-8') as out:
        for i, g in enumerate(games, 1):
            name = g.get('name')
            name_norm = g.get('name_norm') or normalize_title(name or '')
            igdb_id = g.get('igdb_id')

            if not igdb_id or not name:
                continue

            # Già presente nel CSV? → skip
            if name_norm in existing:
                stats['skipped'] += 1
                continue

            rd = parse_date(g.get('release_date'))

            base_doc = {
                '_id':           f"igdb_{igdb_id}",
                'source':        None,
                'name':          name,
                'name_norm':     name_norm,
                'release_date':  to_iso(rd),
                'platforms':     g.get('platforms') or [],
                'genres':        g.get('genres') or [],
                'companies':     g.get('companies') or [],
                'game_type':     'game',
                'igdb_id':       igdb_id,
                'igdb_slug':     g.get('slug'),
                'similar_igdb_ids': g.get('similar_igdb_ids') or [],
                'hltb_image_url':   None,
                'hltb_web_link':    None,
                'hltb_stats_updated_at': None,
            }

            # Gioco futuro? → skip API
            if rd and rd > TODAY:
                base_doc['source'] = 'igdb_future'
                base_doc['hltb'] = None
                base_doc['hltb_reason'] = 'not_released_yet'
                out.write(json.dumps(base_doc, ensure_ascii=False) + '\n')
                stats['new_future'] += 1
                continue

            # Nuovo già uscito → HLTB API
            print(f"[{i}/{len(games)}] {name}")
            results, errore = search_with_retry(hltb, name)

            if results:
                best = max(results, key=lambda e: e.similarity)
                base_doc['source'] = 'hltb_api'
                base_doc['hltb'] = api_entry_to_hltb(best)
                base_doc['hltb_reason'] = None
                base_doc['hltb_game_id'] = best.game_id
                base_doc['hltb_similarity'] = round(best.similarity, 3)
                base_doc['hltb_image_url'] = getattr(best, 'game_image_url', None)
                base_doc['hltb_web_link']  = getattr(best, 'game_web_link', None)
                stats['new_api'] += 1
                print(f"  ✓ {best.game_name} | main={best.main_story}h")
            elif errore:
                base_doc['source'] = 'hltb_api'
                base_doc['hltb'] = None
                base_doc['hltb_reason'] = 'request_failed'
                base_doc['hltb_error'] = errore
                stats['new_not_found'] += 1
            else:
                base_doc['source'] = 'hltb_api'
                base_doc['hltb'] = None
                base_doc['hltb_reason'] = 'not_found'
                stats['new_not_found'] += 1
                print(f"  ✗ nessun risultato")

            out.write(json.dumps(base_doc, ensure_ascii=False) + '\n')
            time.sleep(DELAY)

    # ---------- 4. Riepilogo ----------
    print("\n=== Riepilogo ===")
    print(f"  Nuovi con tempi HLTB     : {stats['new_api']}")
    print(f"  Nuovi futuri (skip API)  : {stats['new_future']}")
    print(f"  Nuovi non trovati        : {stats['new_not_found']}")
    print(f"  Già nel CSV (skip)       : {stats['skipped']}")
    print(f"\n✓ Output: {OUTPUT_JSONL}")


if __name__ == '__main__':
    main()