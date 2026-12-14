#!/usr/bin/env python3
"""
Legge steam_indie_raw.json (oggetto-di-oggetti) e importa in MongoDB.
Nessun JSONL intermedio, nessun mongoimport.
"""

import json
from datetime import datetime, timezone
from pathlib import Path

from pymongo import MongoClient, UpdateOne

# -------------------- Config --------------------
MONGO_URI  = "mongodb://localhost:27017"
MONGO_DB   = "videogiochi"
MONGO_COLL = "steam_indie_reviews"
INPUT      = Path("data/raw/steam_indie_raw.json")
BATCH_SIZE = 500

# -------------------- Funzioni --------------------
def to_datetime(epoch):
    if not epoch or not isinstance(epoch, (int, float)):
        return None
    return datetime.fromtimestamp(epoch, tz=timezone.utc)


def convert_review(r):
    minutes = r.get('playtime_forever') or 0
    return {
        'steamid':                  r.get('steamid'),
        'voted_up':                 r.get('voted_up'),
        'review_text':              r.get('review_text'),
        'votes_up':                 r.get('votes_up'),
        'playtime_forever_minutes': minutes,
        'playtime_forever_hours':   round(minutes / 60, 1) if minutes else 0.0,
        'timestamp':                to_datetime(r.get('timestamp')),
    }


def convert_game(appid_str, g):
    appid = int(appid_str)
    doc = {
        '_id':      appid,
        'appid':    appid,
        'matched':  bool(g.get('matched', False)),
        'name':     g.get('name'),
    }

    if not doc['matched']:
        doc['reviews'] = []
        doc['reviews_count'] = 0
        return doc

    doc['review_score']      = g.get('review_score')
    doc['review_score_desc'] = g.get('review_score_desc')
    doc['total_positive']    = g.get('total_positive')
    doc['total_negative']    = g.get('total_negative')
    doc['total_reviews']     = g.get('total_reviews')

    reviews = [convert_review(r) for r in g.get('reviews_text', [])]

    # Deduplica per steamid (tiene la più recente)
    by_steamid = {}
    for r in reviews:
        sid = r.get('steamid')
        if not sid:
            continue
        prev = by_steamid.get(sid)
        if prev is None or (r['timestamp'] and (not prev['timestamp'] or r['timestamp'] > prev['timestamp'])):
            by_steamid[sid] = r

    doc['reviews']       = list(by_steamid.values()) if by_steamid else reviews
    doc['reviews_count'] = len(doc['reviews'])
    return doc


# -------------------- Main --------------------
def main():
    if not INPUT.exists():
        print(f"❌ File non trovato: {INPUT.resolve()}")
        return

    print(f"Carico {INPUT}...")
    with INPUT.open('r', encoding='utf-8') as f:
        data = json.load(f)
    print(f"  → {len(data)} giochi nel file")

    print(f"Connessione a {MONGO_URI}...")
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    try:
        client.admin.command('ping')
    except Exception as e:
        print(f"❌ MongoDB non raggiungibile: {e}")
        return

    coll = client[MONGO_DB][MONGO_COLL]
    print(f"  → Target: {MONGO_DB}.{MONGO_COLL}")

    ops = []
    totale = 0

    for appid_str, g in data.items():
        doc = convert_game(appid_str, g)
        ops.append(UpdateOne({'_id': doc['_id']}, {'$set': doc}, upsert=True))

        if len(ops) >= BATCH_SIZE:
            coll.bulk_write(ops, ordered=False)
            totale += len(ops)
            ops = []

    if ops:
        coll.bulk_write(ops, ordered=False)
        totale += len(ops)

    print(f"\n✓ Import completato")
    print(f"  Documenti scritti : {totale}")
    print(f"  Documenti in DB   : {coll.count_documents({})}")


if __name__ == '__main__':
    main()