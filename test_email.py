import os, yaml
from datetime import datetime
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv
from litellm import completion

load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
SMTP_USER = os.getenv("SMTP_USER")
SMTP_PASS = os.getenv("SMTP_PASS")
BROTHER_EMAIL = os.getenv("BROTHER_EMAIL")

SYSTEM_PROMPT = """You are an A&R assistant and outreach specialist representing a professional music producer and session guitarist based in Mexico.
Objective: Write a highly personalized, authentic short cold email to an independent artist of any genre, offering mixing, mastering, or production services.
Context: Your client delivers top-tier, label-quality sound at highly competitive rates for the US/UK/Canada and Mexican markets.
Constraints:
- Keep the entire email under 120 words.
- Use an "artist-to-artist" tone.
- NEVER use corporate buzzwords.
Instructions:
- Subject Line: Catchy, non-salesy.
- Icebreaker: Compliment the specific track deeply based on the provided genre, their vibe, and identity.
- The Pitch: Briefly introduce the producer.
- Value Proposition: Emphasize saving time or getting that final 10% polish.
- Call to Action: End with a low-friction question.
"""

leads = [
    {
        'Artist_Name': 'LUNA_MX',
        'Genre': 'Indie Pop',
        'Recent_Track_Name': 'Luces de Ciudad',
        'Vibe_or_Bio_Snippet': '21. Hago música en mi cuarto. Letras tristes sobre beats felices.',
        'URL': 'https://soundcloud.com/luna_mx',
        'Country': 'MX'
    },
    {
        'Artist_Name': 'JayTheKid',
        'Genre': 'Hip Hop',
        'Recent_Track_Name': 'Midnight Drive',
        'Vibe_or_Bio_Snippet': 'Rapper and producer from LA. Just trying to make it.',
        'URL': 'https://soundcloud.com/jaythekid',
        'Country': 'US'
    }
]

print("[*] Generando correos de prueba (IA)...")
for lead in leads:
    prompt = f"Artist_Name: {lead['Artist_Name']}\nRecent_Track_Name: {lead['Recent_Track_Name']}\nGenre: {lead['Genre']}\nVibe_or_Bio_Snippet: {lead['Vibe_or_Bio_Snippet']}"
    response = completion(model="groq/qwen/qwen3.6-27b", messages=[{"role": "system", "content": SYSTEM_PROMPT},{"role": "user", "content": prompt}], temperature=0.7)
    lead['Email_Draft'] = response.choices[0].message.content

html_content = "<h2>Prueba de Validación - Pipeline de Leads</h2><p><i>Nota: Estos son prospectos generados manualmente para comprobar que el sistema de IA y correo funciona correctamente mientras SoundCloud resuelve sus intermitencias.</i></p><ul>"
for lead in leads:
    html_content += f"<li><b>{lead['Artist_Name']}</b> (<a href='{lead['URL']}'>Track</a>)<br><pre>{lead.get('Email_Draft', '')}</pre></li>"
html_content += "</ul>"

msg = MIMEMultipart("alternative")
msg['Subject'] = f"PRUEBA: Nuevos Leads Musicales - {datetime.now().strftime('%Y-%m-%d')}"
msg['From'] = SMTP_USER
msg['To'] = BROTHER_EMAIL
msg.attach(MIMEText(html_content, "html"))

server = smtplib.SMTP('smtp.gmail.com', 587)
server.starttls()
server.login(SMTP_USER, SMTP_PASS)
server.sendmail(SMTP_USER, BROTHER_EMAIL, msg.as_string())
server.quit()
print("[+] Correo de prueba enviado.")
