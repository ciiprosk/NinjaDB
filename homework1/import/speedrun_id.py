import json
import time
import requests
from pathlib import Path

# --- CONFIGURAZIONE ---
SCRIPT_DIR = Path(__file__).resolve().parent
INPUT_FILE = SCRIPT_DIR / "speedrun.json"
OUTPUT_FILE = SCRIPT_DIR / "giochi_risolti.jsonl"
API_URL = "https://www.speedrun.com/api/v1/games"


def estrai_id_leggero(percorso: Path) -> list[str]:
    """
    Legge il JSONL una riga alla volta e restituisce i game_id univoci.
    """
    id_univoci: list[str] = []
    visti = set()

    with percorso.open("r", encoding="utf-8") as file:
        for numero_riga, riga in enumerate(file, start=1):
            if not riga.strip():
                continue
            try:
                record = json.loads(riga)
            except json.JSONDecodeError as errore:
                raise ValueError(
                    f"JSON non valido alla riga {numero_riga} di '{percorso}'"
                ) from errore

            if not isinstance(record, dict):
                raise ValueError(
                    f"Record non valido alla riga {numero_riga}: atteso un oggetto JSON"
                )

            game_id = record.get("game_id")
            if isinstance(game_id, str) and game_id and game_id not in visti:
                visti.add(game_id)
                id_univoci.append(game_id)

    return id_univoci


def leggi_id_recuperati(percorso: Path) -> set[str]:
    """
    Legge gli ID già salvati e scarta solo un'eventuale ultima riga troncata.
    """
    if not percorso.exists():
        return set()

    recuperati = set()
    with percorso.open("r+b") as file:
        ultima_posizione_valida = 0
        while True:
            riga = file.readline()
            if not riga:
                break

            completa = riga.endswith(b"\n")
            try:
                record = json.loads(riga.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as errore:
                if not completa:
                    file.seek(ultima_posizione_valida)
                    file.truncate()
                    print("Rimossa l'ultima riga incompleta di giochi_risolti.jsonl.")
                    break
                raise ValueError(
                    f"JSON non valido in '{percorso}' alla riga successiva "
                    f"a {len(recuperati)} record validi."
                ) from errore

            if not isinstance(record, dict) or not isinstance(record.get("game_id"), str):
                raise ValueError(
                    f"Record non valido in '{percorso}': game_id mancante o non testuale."
                )

            recuperati.add(record["game_id"])
            ultima_posizione_valida = file.tell()

            if not completa:
                file.seek(0, 2)
                file.write(b"\n")
                file.flush()

    return recuperati


def main():
    if not INPUT_FILE.exists():
        print(f"Errore: file '{INPUT_FILE}' non trovato.")
        raise SystemExit(1)

    print("Scansione dei game_id univoci in corso...")
    game_ids = estrai_id_leggero(INPUT_FILE)
    recuperati = leggi_id_recuperati(OUTPUT_FILE)
    da_recuperare = [gid for gid in game_ids if gid not in recuperati]
    print(
        f"Trovati {len(game_ids)} giochi univoci; "
        f"{len(recuperati)} già salvati, {len(da_recuperare)} da recuperare.\n"
    )

    with requests.Session() as session, OUTPUT_FILE.open("a", encoding="utf-8") as out_f:
        for idx, gid in enumerate(da_recuperare, start=1):
            while True:
                try:
                    resp = session.get(f"{API_URL}/{gid}", timeout=10)

                    if resp.status_code in (420, 429):
                        print(f"[Rate Limit] Pausa 15s per '{gid}'...")
                        time.sleep(15)
                        continue

                    if resp.status_code == 404:
                        record = {"game_id": gid, "name": None, "release_date": None}
                    else:
                        resp.raise_for_status()
                        data = resp.json().get("data", {})
                        name = data.get("names", {}).get("international")
                        release_date = data.get("release-date") or (
                            str(data["released"]) if data.get("released") else None
                        )
                        record = {
                            "game_id": gid,
                            "name": name,
                            "release_date": release_date,
                        }

                    out_f.write(json.dumps(record, ensure_ascii=False) + "\n")
                    out_f.flush()
                    recuperati.add(gid)
                    print(
                        f"[{idx}/{len(da_recuperare)}] {gid} -> "
                        f"{record['name']} ({record['release_date']})"
                    )
                    break

                except requests.RequestException as e:
                    print(f"[Errore] '{gid}': {e}. Riprovo tra 1 secondo...")
                    time.sleep(1)

            if idx < len(da_recuperare):
                time.sleep(0.65)

    print(f"\nCompletato! Output salvato in '{OUTPUT_FILE}'.")


if __name__ == "__main__":
    main()