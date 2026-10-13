import os
import random
import smtplib
import yaml
import requests
import json
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv
from litellm import completion
from bs4 import BeautifulSoup
from duckduckgo_search import DDGS
import spotipy
from spotipy.oauth2 import SpotifyClientCredentials

# Cargar variables de entorno
load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
SMTP_USER = os.getenv("SMTP_USER")
SMTP_PASS = os.getenv("SMTP_PASS")
BROTHER_EMAIL = os.getenv("BROTHER_EMAIL")
OBSIDIAN_VAULT_PATH = os.getenv("OBSIDIAN_VAULT_PATH")

SPOTIFY_CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID")
SPOTIFY_CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET")

def get_system_prompt(source):
    base_prompt = """You are an A&R assistant and outreach specialist representing a professional music producer and session guitarist based in Mexico.
Objective: Write a highly personalized, authentic short cold message to an independent artist of any genre, offering mixing, mastering, or production services.
Context: Your client delivers top-tier, label-quality sound at highly competitive rates for the US/UK/Canada and Mexican markets.
Constraints:
- Keep the entire message under 100 words.
- Use an "artist-to-artist" tone: relaxed, professional, and genuine.
- NEVER use corporate buzzwords or generic spam phrases like "I hope this email finds you well" or "synergy".
Instructions:
- Icebreaker: Compliment their recent work, vibe, and identity based on the provided context. Make it sound like you actually listened and appreciated their specific style.
- The Pitch: Briefly introduce the producer (who works across all genres).
- Value Proposition: Emphasize saving time or getting that final 10% polish.
- Call to Action: End with a low-friction question (e.g., working on new music? open to hearing a quick portfolio link?).
"""
    if source == 'bandcamp':
        base_prompt += "\nFormat this as an email. Subject Line: Catchy, non-salesy (mentioning their recent release/track)."
    elif source == 'instagram':
        base_prompt += "\nFormat this as a short Instagram Direct Message (DM). Do not include a subject line. Focus heavily on their visual/musical vibe from their bio."
    else: # spotify
        base_prompt += "\nFormat this as an Instagram DM or Email. Focus on their presence on Spotify and their recent track."
    
    return base_prompt

def sanitize_filename(name):
    return "".join([c for c in name if c.isalpha() or c.isdigit() or c==' ']).rstrip().replace(" ", "_")

def extract_bandcamp():
    print("  -> Ejecutando extracción: Bandcamp")
    leads = []
    tags = ['mexico', 'cdmx', 'indie-pop', 'indie-rock', 'bedroom-pop']
    search_tag = random.choice(tags)
    url = f"https://bandcamp.com/tag/{search_tag}"
    
    try:
        response = requests.get(url, timeout=10)
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Bandcamp tag pages have a list of items
        items = soup.select('li.item')
        for item in items[:15]:
            try:
                artist = item.select_one('.item-subtext').text.strip() if item.select_one('.item-subtext') else 'Unknown'
                title = item.select_one('.item-title').text.strip() if item.select_one('.item-title') else 'Release'
                link = item.select_one('a')['href']
                
                # Fetch artist page for location (optional but good)
                leads.append({
                    'Artist_Name': artist,
                    'Genre': search_tag,
                    'Recent_Track_Name': title,
                    'Vibe_or_Bio_Snippet': f'Reciente lanzamiento en Bandcamp bajo la etiqueta {search_tag}.',
                    'URL': link,
                    'Source': 'Bandcamp'
                })
                if len(leads) >= 5:
                    break
            except Exception as e:
                continue
    except Exception as e:
        print(f"Error en Bandcamp: {e}")
        
    return leads

def extract_instagram():
    print("  -> Ejecutando extracción: Instagram (OSINT)")
    leads = []
    queries = [
        'site:instagram.com "#indieartist" "mexico"',
        'site:instagram.com "bedroom pop" "cdmx"',
        'site:instagram.com "cantautor" "independiente"',
        'site:instagram.com "#unsignedartist" "mexico"'
    ]
    query = random.choice(queries)
    
    try:
        results = DDGS().text(query, max_results=10)
        for r in results:
            title = r.get('title', '')
            body = r.get('body', '')
            link = r.get('href', '')
            
            # Simple parsing: "Name (@username) • Instagram photos..."
            artist_name = title.split('(@')[0].strip() if '(@' in title else title.split('•')[0].strip()
            
            if 'instagram.com' in link and 'explore' not in link and 'tags' not in link:
                leads.append({
                    'Artist_Name': artist_name,
                    'Genre': 'Indie / OSINT',
                    'Recent_Track_Name': 'N/A (Instagram Profile)',
                    'Vibe_or_Bio_Snippet': body[:150],
                    'URL': link,
                    'Source': 'Instagram'
                })
                if len(leads) >= 5:
                    break
    except Exception as e:
        print(f"Error en Instagram OSINT: {e}")
        
    return leads

def extract_spotify():
    print("  -> Ejecutando extracción: Spotify")
    leads = []
    if not SPOTIFY_CLIENT_ID or not SPOTIFY_CLIENT_SECRET:
        print("  [!] Faltan credenciales de Spotify. Saltando...")
        return leads
        
    try:
        sp = spotipy.Spotify(auth_manager=SpotifyClientCredentials(
            client_id=SPOTIFY_CLIENT_ID,
            client_secret=SPOTIFY_CLIENT_SECRET
        ))
        
        tags = ['indie mexico', 'pop alternativo', 'rock mexicano', 'bedroom pop']
        query = random.choice(tags)
        results = sp.search(q=query, type='artist', limit=10)
        for artist in results['artists']['items']:
            followers = artist.get('followers', {}).get('total', 0)
            if followers < 15000 and followers > 100:
                track_name = 'Música en Spotify'
                genres = ", ".join(artist.get('genres', [])) if artist.get('genres') else query
                
                leads.append({
                    'Artist_Name': artist['name'],
                    'Genre': genres,
                    'Recent_Track_Name': track_name,
                    'Vibe_or_Bio_Snippet': f"Artista emergente en Spotify con {followers} seguidores.",
                    'URL': artist['external_urls'].get('spotify', ''),
                    'Source': 'Spotify'
                })
                if len(leads) >= 5:
                    break
    except Exception as e:
        print(f"Error en Spotify: {e}")
        
    return leads

def node1_extract_leads():
    """Extract leads from rotating sources."""
    print("[*] Iniciando Nodo 1: Extracción Multicanal...")
    sources = ['bandcamp', 'instagram', 'spotify']
    random.shuffle(sources) # Round Robin
    
    leads = []
    for source in sources:
        if source == 'bandcamp':
            leads = extract_bandcamp()
        elif source == 'instagram':
            leads = extract_instagram()
        elif source == 'spotify':
            leads = extract_spotify()
            
        if leads: # If we successfully got leads from this source, break and proceed
            print(f"[+] Nodo 1 completado. Leads extraídos ({source}): {len(leads)}")
            return leads
            
    print("[-] No se pudieron extraer leads de ninguna fuente.")
    return []

def node2_deduplicate(leads, obsidian_path):
    print("[*] Iniciando Nodo 2: Deduplicación...")
    new_leads = []
    if not os.path.exists(obsidian_path):
        os.makedirs(obsidian_path)
    existing_files = os.listdir(obsidian_path)
    for lead in leads:
        filename = f"{sanitize_filename(lead['Artist_Name'])}.md"
        if filename not in existing_files:
            new_leads.append(lead)
    print(f"[+] Nodo 2 completado. Leads nuevos: {len(new_leads)}")
    return new_leads

def node3_generate_emails(new_leads):
    print("[*] Iniciando Nodo 3: Generación de Correos/DMs (IA)...")
    os.environ["GROQ_API_KEY"] = GROQ_API_KEY
    for lead in new_leads:
        prompt = f"Artist_Name: {lead['Artist_Name']}\nRecent_Track_Name: {lead['Recent_Track_Name']}\nGenre: {lead['Genre']}\nVibe_or_Bio_Snippet: {lead['Vibe_or_Bio_Snippet']}"
        system_p = get_system_prompt(lead['Source'].lower())
        try:
            response = completion(
                model="groq/qwen/qwen3.6-27b", 
                messages=[
                    {"role": "system", "content": system_p},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7
            )
            email_draft = response.choices[0].message.content
            lead['Email_Draft'] = email_draft
            print(f"  - Borrador generado para {lead['Artist_Name']}")
        except Exception as e:
            print(f"Error generando email para {lead['Artist_Name']}: {e}")
            lead['Email_Draft'] = "Error generating draft."
    print("[+] Nodo 3 completado.")
    return new_leads

def node4_distribute_and_register(processed_leads, obsidian_path):
    if not processed_leads:
        print("[*] No hay leads nuevos para procesar.")
        return
    print("[*] Iniciando Nodo 4: Registro y Distribución...")
    
    html_content = "<h2>Resumen Diario de Leads (Multicanal)</h2><ul>"
    for lead in processed_leads:
        filename = f"{sanitize_filename(lead['Artist_Name'])}.md"
        filepath = os.path.join(obsidian_path, filename)
        
        frontmatter = {
            'status': 'contactado',
            'date': datetime.now().strftime("%Y-%m-%d"),
            'email': '',
            'genre': lead['Genre'],
            'url': lead['URL'],
            'source': lead['Source']
        }
        
        content = f"---\n{yaml.dump(frontmatter)}---\n\n# {lead['Artist_Name']}\n\n## Origen: {lead['Source']}\n\n## Borrador de Contacto\n\n{lead.get('Email_Draft', '')}"
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
            
        html_content += f"<li><b>{lead['Artist_Name']}</b> (<a href='{lead['URL']}'>{lead['Source']}</a>)<br><pre>{lead.get('Email_Draft', '')}</pre></li>"
        
    html_content += "</ul>"
    
    msg = MIMEMultipart("alternative")
    msg['Subject'] = f"Nuevos Leads Musicales - {datetime.now().strftime('%Y-%m-%d')}"
    msg['From'] = SMTP_USER
    msg['To'] = BROTHER_EMAIL
    msg.attach(MIMEText(html_content, "html"))
    
    try:
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(SMTP_USER, SMTP_PASS)
        server.sendmail(SMTP_USER, BROTHER_EMAIL, msg.as_string())
        server.quit()
        print(f"[+] Correo enviado a {BROTHER_EMAIL}")
    except Exception as e:
        print(f"Error enviando correo: {e}")
    print("[+] Nodo 4 completado.")

if __name__ == "__main__":
    leads = node1_extract_leads()
    new_leads = node2_deduplicate(leads, OBSIDIAN_VAULT_PATH)
    processed_leads = node3_generate_emails(new_leads)
    node4_distribute_and_register(processed_leads, OBSIDIAN_VAULT_PATH)
    print("ETL Pipeline Finalizado.")
