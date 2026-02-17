from fastapi import FastAPI, APIRouter, HTTPException
from fastapi.responses import HTMLResponse, StreamingResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.cors import CORSMiddleware
import os
import logging
import sqlite3
import json
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, Dict, Any
import uuid
from datetime import datetime, timezone
import a2s
import asyncio
import socket
import time
import zipfile
import io

# ── Logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
logger = logging.getLogger(__name__)

# ── SQLite setup (zero config, file lives in /data on Render or ./data locally)
DB_PATH = Path(os.environ.get("DATA_DIR", "/data")) / "cs_server.db"
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

def get_db():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS widget_configs (
                config_id TEXT PRIMARY KEY,
                server_ip TEXT NOT NULL,
                server_port INTEGER NOT NULL,
                enabled_fields TEXT NOT NULL,
                theme TEXT NOT NULL DEFAULT 'neon',
                accent_color TEXT NOT NULL DEFAULT '#00ff88',
                background_color TEXT NOT NULL DEFAULT '#0f0f14',
                text_color TEXT NOT NULL DEFAULT '#e0e0e0',
                font_family TEXT NOT NULL DEFAULT '''Space Grotesk'', sans-serif',
                refresh_interval INTEGER NOT NULL DEFAULT 30,
                dark_mode INTEGER NOT NULL DEFAULT 1,
                border_radius INTEGER NOT NULL DEFAULT 16,
                border_style TEXT NOT NULL DEFAULT 'solid',
                shadow_intensity INTEGER NOT NULL DEFAULT 50,
                animation_speed TEXT NOT NULL DEFAULT 'normal',
                layout TEXT NOT NULL DEFAULT 'default',
                created_at TEXT NOT NULL
            )
        """)
        conn.commit()

init_db()

# ── FastAPI app ───────────────────────────────────────────────────────────────
app = FastAPI()
api_router = APIRouter(prefix="/api")

# ── Models ────────────────────────────────────────────────────────────────────
class ServerQueryRequest(BaseModel):
    ip: str
    port: int

class WidgetConfigCreate(BaseModel):
    server_ip: str
    server_port: int
    enabled_fields: Dict[str, bool]
    theme: str = "neon"
    accent_color: str = "#00ff88"
    background_color: str = "#0f0f14"
    text_color: str = "#e0e0e0"
    font_family: str = "'Space Grotesk', sans-serif"
    refresh_interval: int = 30
    dark_mode: bool = True
    border_radius: int = 16
    border_style: str = "solid"
    shadow_intensity: int = 50
    animation_speed: str = "normal"
    layout: str = "default"

# ── CS Server Query ───────────────────────────────────────────────────────────
def query_cs_server(ip: str, port: int, timeout: float = 3.0) -> Dict[str, Any]:
    try:
        address = (ip, port)
        start = time.time()
        info = a2s.info(address, timeout=timeout)
        ping = (time.time() - start) * 1000
        try:
            players = a2s.players(address, timeout=timeout)
            player_list = [{"name": p.name, "score": p.score, "duration": p.duration} for p in players if p.name]
        except Exception:
            player_list = []
        return {
            "success": True,
            "data": {
                "hostname": info.server_name,
                "map": info.map_name,
                "current_players": info.player_count,
                "max_players": info.max_players,
                "game": info.game,
                "server_type": str(info.server_type),
                "os": str(info.platform),
                "password_protected": info.password_protected,
                "vac_enabled": info.vac_enabled,
                "ping": round(ping, 2),
                "player_list": player_list
            }
        }
    except socket.timeout:
        return {"success": False, "error": "Connection timeout - server may be offline"}
    except ConnectionRefusedError:
        return {"success": False, "error": "Connection refused - invalid IP or port"}
    except Exception as e:
        return {"success": False, "error": f"Failed to query server: {str(e)}"}

# ── API Routes ────────────────────────────────────────────────────────────────
@api_router.get("/health")
async def health():
    return {"status": "ok"}

@api_router.post("/query-server")
async def query_server(req: ServerQueryRequest):
    result = await asyncio.to_thread(query_cs_server, req.ip, req.port)
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["error"])
    return result["data"]

@api_router.post("/save-config")
async def save_config(config: WidgetConfigCreate):
    config_id = str(uuid.uuid4())
    created_at = datetime.now(timezone.utc).isoformat()
    with get_db() as conn:
        conn.execute("""
            INSERT INTO widget_configs VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            config_id, config.server_ip, config.server_port,
            json.dumps(config.enabled_fields), config.theme,
            config.accent_color, config.background_color, config.text_color,
            config.font_family, config.refresh_interval,
            1 if config.dark_mode else 0,
            config.border_radius, config.border_style,
            config.shadow_intensity, config.animation_speed,
            config.layout, created_at
        ))
        conn.commit()
    return {"config_id": config_id, "created_at": created_at, **config.model_dump()}

@api_router.get("/config/{config_id}")
async def get_config(config_id: str):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM widget_configs WHERE config_id=?", (config_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Configuration not found")
    d = dict(row)
    d["enabled_fields"] = json.loads(d["enabled_fields"])
    d["dark_mode"] = bool(d["dark_mode"])
    return d

@api_router.get("/server-status/{config_id}")
async def get_server_status(config_id: str):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM widget_configs WHERE config_id=?", (config_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Configuration not found")
    config = dict(row)
    config["enabled_fields"] = json.loads(config["enabled_fields"])
    result = await asyncio.to_thread(query_cs_server, config["server_ip"], config["server_port"])
    if not result["success"]:
        return {"success": False, "error": result["error"]}
    filtered = {k: v for k, v in result["data"].items() if config["enabled_fields"].get(k)}
    return {
        "success": True,
        "data": filtered,
        "config": {
            "theme": config["theme"],
            "accent_color": config["accent_color"],
            "font_family": config["font_family"],
            "dark_mode": bool(config["dark_mode"]),
            "refresh_interval": config["refresh_interval"]
        }
    }

@api_router.get("/widget/{config_id}", response_class=HTMLResponse)
async def serve_widget(config_id: str):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM widget_configs WHERE config_id=?", (config_id,)).fetchone()
    if not row:
        return HTMLResponse("<div style='color:red;padding:20px;'>Widget not found</div>", status_code=404)
    config = dict(row)
    ac = config["accent_color"]
    dm = bool(config["dark_mode"])
    ff = config["font_family"]
    ri = config["refresh_interval"]

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>CS Server Status</title>
<link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{font-family:{ff};background:transparent;color:{'#e0e0e0' if dm else '#1a1a1a'};padding:16px}}
.w{{background:{'rgba(15,15,20,0.95)' if dm else 'rgba(255,255,255,0.95)'};border-radius:16px;padding:20px;border:1px solid {'rgba(0,255,136,0.3)' if dm else 'rgba(0,0,0,0.1)'};max-width:600px}}
.t{{font-size:18px;font-weight:600;margin-bottom:16px;color:{ac}}}
.g{{display:grid;gap:12px}}
.i{{display:flex;justify-content:space-between;padding:10px;background:{'rgba(255,255,255,0.05)' if dm else 'rgba(0,0,0,0.03)'};border-radius:8px;border-left:3px solid {ac}}}
.l{{font-weight:500;opacity:.7;font-size:14px}}
.v{{font-weight:600;font-size:14px}}
.e{{color:#ff4444;padding:12px;text-align:center}}
.ld{{text-align:center;padding:20px;opacity:.6}}
</style>
</head>
<body>
<div class="w" id="w"><div class="ld">Loading...</div></div>
<script>
async function load(){{
  try{{
    const r=await fetch('/api/server-status/{config_id}');
    const j=await r.json();
    if(!j.success){{document.getElementById('w').innerHTML='<div class="e">❌ '+(j.error||'Offline')+'</div>';return}}
    const d=j.data;let h='';
    if(d.hostname)h+='<div class="t">'+d.hostname+'</div>';
    h+='<div class="g">';
    if(d.map)h+='<div class="i"><span class="l">🗺️ Map</span><span class="v">'+d.map+'</span></div>';
    if(d.current_players!==undefined)h+='<div class="i"><span class="l">👥 Players</span><span class="v">'+d.current_players+(d.max_players!==undefined?'/'+d.max_players:'')+'</span></div>';
    if(d.game)h+='<div class="i"><span class="l">🎮 Game</span><span class="v">'+d.game+'</span></div>';
    if(d.ping!==undefined)h+='<div class="i"><span class="l">📡 Ping</span><span class="v">'+d.ping+'ms</span></div>';
    if(d.password_protected!==undefined)h+='<div class="i"><span class="l">🔒 Password</span><span class="v">'+(d.password_protected?'Yes':'No')+'</span></div>';
    if(d.vac_enabled!==undefined)h+='<div class="i"><span class="l">🛡️ VAC</span><span class="v">'+(d.vac_enabled?'Enabled':'Disabled')+'</span></div>';
    if(d.player_list&&d.player_list.length){{h+='<div class="i" style="flex-direction:column"><span class="l">Players Online</span><div>';d.player_list.forEach(p=>{{h+='<div style="padding:4px 0;font-size:13px">'+p.name+' — '+p.score+'pts</div>';}});h+='</div></div>';}}
    h+='</div>';
    document.getElementById('w').innerHTML=h;
  }}catch(e){{document.getElementById('w').innerHTML='<div class="e">Failed to load</div>';}}
}}
load();setInterval(load,{ri*1000});
</script>
</body></html>"""
    return HTMLResponse(content=html)

@api_router.get("/download-project")
async def download_project():
    try:
        buf = io.BytesIO()
        project_root = Path("/app")
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for f in ["backend/server.py", "backend/requirements.txt", "Dockerfile", "render.yaml", "README.md"]:
                fp = project_root / f
                if fp.exists():
                    zf.write(str(fp), f"cs-server-embed-generator/{f}")
            for f in project_root.glob("frontend/src/**/*"):
                if f.is_file():
                    zf.write(str(f), "cs-server-embed-generator/" + str(f.relative_to(project_root)))
        buf.seek(0)
        return StreamingResponse(buf, media_type="application/zip",
            headers={"Content-Disposition": f"attachment; filename=cs-server-embed-generator-{int(time.time())}.zip"})
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ── App setup ─────────────────────────────────────────────────────────────────
app.include_router(api_router)

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

# Serve React build (must come last)
STATIC_DIR = Path(__file__).parent.parent / "frontend" / "build"
if STATIC_DIR.exists():
    static_assets = STATIC_DIR / "static"
    if static_assets.exists():
        app.mount("/static", StaticFiles(directory=str(static_assets)), name="static")

    @app.get("/{full_path:path}")
    async def serve_react(full_path: str):
        return FileResponse(str(STATIC_DIR / "index.html"))

    @app.get("/")
    async def serve_root():
        return FileResponse(str(STATIC_DIR / "index.html"))
