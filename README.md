# Music Intelligence & Autonomous Outreach Agent

Autonomous artist-discovery and outreach pipeline built in Python, combining the **Spotify Web API**, Bandcamp discovery, **LiteLLM / Groq** structured generation, and a Markdown/Obsidian CRM.

## Key Features
- **Multi-Channel Discovery**: Queries Spotify Web API metadata and external artist profiles to identify emerging talent.
- **LLM Outreach with Guardrails**: Uses LiteLLM / Groq with environment-managed credentials (`os.getenv`) and structured validation to generate context-aware, hallucination-free messages.
- **Automated Dispatch & CRM Sync**: Integrates SMTP dispatch (`test_email.py`) and Markdown CRM tracking.

## Stack
- Python, Spotify Web API (`spotipy`), LiteLLM, Groq LLM API, BeautifulSoup4, Pydantic, SMTP.

## Configuration
Set the following environment variables before running (never commit `.env` files):
```bash
export SPOTIFY_CLIENT_ID="..."
export SPOTIFY_CLIENT_SECRET="..."
export GROQ_API_KEY="..."
export SMTP_USER="..."
export SMTP_PASS="..."
```
