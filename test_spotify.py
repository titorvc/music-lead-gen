import os, sys; sys.path.append(os.getcwd())
import music_lead_gen as mg

def forced_extract_spotify():
    import random, spotipy
    from spotipy.oauth2 import SpotifyClientCredentials
    print("  -> Ejecutando extracción forzada: Spotify (Ignorando límite de followers para prueba)")
    leads = []
    sp = spotipy.Spotify(auth_manager=SpotifyClientCredentials(
        client_id=mg.SPOTIFY_CLIENT_ID,
        client_secret=mg.SPOTIFY_CLIENT_SECRET
    ))
    tags = ['pop alternativo', 'rock mexicano', 'bedroom pop']
    query = random.choice(tags)
    results = sp.search(q=query, type='artist', limit=10)
    
    for artist in results['artists']['items'][:3]:
        followers = artist.get('followers', {}).get('total', 0)
        track_name = 'Música en Spotify'
        genres = ", ".join(artist.get('genres', [])) if artist.get('genres') else query
        
        leads.append({
            'Artist_Name': artist['name'],
            'Genre': genres,
            'Recent_Track_Name': track_name,
            'Vibe_or_Bio_Snippet': f"Artista en Spotify con {followers} seguidores.",
            'URL': artist['external_urls'].get('spotify', ''),
            'Source': 'Spotify'
        })
    return leads

leads = forced_extract_spotify()
emails = mg.node3_generate_emails(leads)
mg.node4_distribute_and_register(emails, mg.OBSIDIAN_VAULT_PATH)
