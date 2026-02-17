# 🎮 CS Server Embed Generator

## Deploy to Render — One Click

1. Push this folder to a GitHub repo
2. Go to render.com → **New → Web Service**
3. Connect your repo
4. Set **Runtime: Docker**
5. Click **Deploy**

That's it. No environment variables. No database setup. It just works.

---

## What it does

Generate embeddable real-time widgets for Counter-Strike 1.6 servers.
Enter a server IP → customize the widget → get an iframe embed code.

## Stack

- **FastAPI** (Python) — API + static file server
- **SQLite** — zero-config database, stored in /data
- **React** — frontend, built into the Docker image

## Local dev with Docker

```bash
docker build -t cs-embed .
docker run -p 8000:8000 cs-embed
# Open http://localhost:8000
```
