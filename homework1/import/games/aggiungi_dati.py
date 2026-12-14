import requests
import time
import json
from tqdm import tqdm

# Credenziali e Autenticazione Twitch (inserisci qui le nuove credenziali rigenerate)
CLIENT_ID = 'oigwbhp26uz30jo2mj2dyg6pjqpkb1'
CLIENT_SECRET = '5n923ji6n8qx2qra3rhapnjm7z7qah'

auth_url = f"https://id.twitch.tv/oauth2/token?client_id={CLIENT_ID}&client_secret={CLIENT_SECRET}&grant_type=client_credentials"
auth_response = requests.post(auth_url).json()
access_token = auth_response['access_token']

headers = {
    'Client-ID': CLIENT_ID,
    'Authorization': f'Bearer {access_token}',
    'Accept': 'application/json'
}

json_filename = 'igdb_games.json'

# Mappa degli Status di IGDB
STATUS_MAP = {
    0: "Released", 2: "Alpha", 3: "Beta", 4: "Early Access",
    5: "Offline", 6: "Cancelled", 7: "Rumored", 8: "Delisted"
}

# 1. Carica il JSON esistente
print("Caricamento del file JSON in corso...")
with open(json_filename, 'r', encoding='utf-8') as f:
    saved_games = json.load(f)

games_dict = {game['id']: game for game in saved_games}

# 2. Filtra i giochi a cui manca 'themes' oppure hanno 'characters' mancante/vuoto
ids_to_update = [
    game_id for game_id, game_data in games_dict.items()
    if 'themes' not in game_data or not game_data.get('characters')
]
total_to_update = len(ids_to_update)

print(f"Giochi totali nel JSON: {len(saved_games)}")
print(f"Giochi da aggiornare: {total_to_update}\n")

limit = 500
save_interval = 10

with tqdm(total=total_to_update, desc="Aggiornamento Dati", unit="giochi") as pbar:
    for i in range(0, total_to_update, limit):
        chunk_ids = ids_to_update[i:i+limit]
        chunk_ids_set = set(chunk_ids)
        ids_string = ','.join(map(str, chunk_ids))
        
        # --- CHIAMATA 1: Dati base dal endpoint /games ---
        query_games = f"""
        fields id, franchises.name, collection.name, status, themes.name; 
        where id = ({ids_string}); 
        limit {limit};
        """
        
        response = requests.post('https://api.igdb.com/v4/games', headers=headers, data=query_games)
        
        if response.status_code != 200:
            print(f"\n[ERRORE API IGDB - Games] Codice {response.status_code}")
            print(f"Dettagli: {response.json()}")
            break
            
        new_data = response.json()
        
        # Inizializza i campi di default per tutti i 500 giochi del blocco
        for cid in chunk_ids:
            games_dict[cid].setdefault('themes', [])
            games_dict[cid].setdefault('status', 'Unknown')
            games_dict[cid]['characters'] = []  # Reset lista personaggi per evitare duplicati
        
        # Sovrascrive con i dati reali arrivati da IGDB
        if isinstance(new_data, list):
            for new_game in new_data:
                if 'id' not in new_game:
                    continue
                    
                game_id = new_game['id']
                
                if 'themes' in new_game:
                    games_dict[game_id]['themes'] = new_game['themes']
                if 'franchises' in new_game:
                    games_dict[game_id]['franchises'] = new_game['franchises']
                if 'collection' in new_game:
                    games_dict[game_id]['collection'] = new_game['collection']
                if 'status' in new_game:
                    status_id = new_game['status']
                    games_dict[game_id]['status'] = STATUS_MAP.get(status_id, f"Unknown ({status_id})")

        time.sleep(0.3)  # Rispetta il rate limit (max 4 req/sec)

        # --- CHIAMATA 2: Personaggi dal endpoint /characters CON PAGINAZIONE ---
        char_offset = 0
        while True:
            query_chars = f"""
            fields id, name, games; 
            where games = ({ids_string}); 
            limit 500;
            offset {char_offset};
            """
            
            char_response = requests.post('https://api.igdb.com/v4/characters', headers=headers, data=query_chars)
            
            if char_response.status_code == 200:
                chars_data = char_response.json()
                
                # Esce dal ciclo se non ci sono più risultati
                if not isinstance(chars_data, list) or len(chars_data) == 0:
                    break
                    
                for char in chars_data:
                    char_info = {"id": char["id"], "name": char.get("name", "Unknown")}
                    for gid in char.get("games", []):
                        if gid in chunk_ids_set:
                            games_dict[gid]['characters'].append(char_info)
                
                # Se i risultati sono meno di 500, è l'ultima pagina disponibile per questo blocco
                if len(chars_data) < 500:
                    break
                    
                char_offset += 500
                time.sleep(0.3)  # Pausa tra una pagina e l'altra per evitare HTTP 429
            else:
                print(f"\n[AVVISO API IGDB - Characters (offset {char_offset})] Codice {char_response.status_code}")
                break

        pbar.update(len(chunk_ids))

        if ((i // limit) + 1) % save_interval == 0:
            with open(json_filename, 'w', encoding='utf-8') as f:
                json.dump(list(games_dict.values()), f, indent=4, ensure_ascii=False)

# Salvataggio finale su disco al termine (o in caso di interruzione con break)
print("\nSalvataggio finale dei dati su file JSON in corso...")
with open(json_filename, 'w', encoding='utf-8') as f:
    json.dump(list(games_dict.values()), f, indent=4, ensure_ascii=False)
print("Salvataggio completato con successo!")