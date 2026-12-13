import os
import json
import glob
from multiprocessing import Pool, cpu_count

# Imposta i percorsi delle tue cartelle
INPUT_DIR = "./raw_data/speedrun"        # Cartella contenente i 280 file JSON grezzi
OUTPUT_FILE = "./import/speedruns_clean.json"  # File di output per mongoimport

def process_file(file_path):
    """
    Legge un singolo file JSON di Speedrun.com, applica la whitelist
    e filtra solo le run verificate.
    """
    clean_runs = []
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            
        # Gestisce sia array diretti che oggetti API con chiave "data"
        runs = data if isinstance(data, list) else data.get("data", [])
        
        for run in runs:
            # 1. Filtro: Escludere run non verificate o rejected
            status = run.get("status", {})
            if status.get("status") != "verified":
                continue
            
            # 2. Estrazione chiavi essenziali
            run_id = run.get("id")
            game_id = run.get("game")
            category_id = run.get("category")
            
            # Tempi (manteniamo solo primary_t in secondi)
            times = run.get("times", {})
            primary_t = times.get("primary_t")
            
            # Scarta se mancano gli identificatori fondamentali
            if not run_id or not game_id or primary_t is None:
                continue
            
            # Giocatori: estrae l'ID del primo runner utente
            players = run.get("players", [])
            player_ids = [p.get("id") for p in players if isinstance(p, dict) and p.get("rel") == "user" and p.get("id")]
            player_id = player_ids[0] if player_ids else "guest"
            
            # Video URL
            videos = run.get("videos", {})
            video_url = None
            if isinstance(videos, dict) and "links" in videos and len(videos["links"]) > 0:
                video_url = videos["links"][0].get("uri")
            
            # Dati di sistema approvati dal gruppo (inclusa la regione per le query comparative)
            system = run.get("system", {})
            platform_id = system.get("platform")
            emulated = system.get("emulated", False)
            region_id = system.get("region")
            
            date = run.get("date")
            
            # Struttura finale pulita del documento per MongoDB
            clean_run = {
                "_id": run_id,
                "game_id": game_id,
                "category_id": category_id,
                "player_id": player_id,
                "primary_time_s": primary_t,
                "video_url": video_url,
                "date": date,
                "platform_id": platform_id,
                "emulated": emulated,
                "region_id": region_id
            }
            clean_runs.append(clean_run)
            
    except Exception as e:
        print(f"Errore durante l'elaborazione del file {file_path}: {e}")
        
    return clean_runs

def main():
    json_files = glob.glob(os.path.join(INPUT_DIR, "*.json"))
    if not json_files:
        print(f"Nessun file JSON trovato in '{INPUT_DIR}'. Verifica il percorso!")
        return

    num_cores = cpu_count()
    print(f"Trovati {len(json_files)} file JSON. Inizio elaborazione su {num_cores} core CPU...")
    
    all_runs = []
    # Esecuzione in parallelo su tutti i core disponibili
    with Pool(processes=num_cores) as pool:
        results = pool.map(process_file, json_files)
        
    for res in results:
        all_runs.extend(res)
        
    print(f"Elaborazione completata. Totale run verificate estratte: {len(all_runs)}")
    
    # Salvataggio in formato NDJSON (Newline Delimited JSON, ottimale per mongoimport)
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        for run in all_runs:
            f.write(json.dumps(run) + "\n")
            
    print(f"File salvato con successo in: {OUTPUT_FILE}")
    print("\n--- COMANDO PER IMPORTARE IN MONGODB ---")
    print(f"mongoimport --db videogiochi --collection speedruns --file {OUTPUT_FILE}\n")

if __name__ == "__main__":
    main()