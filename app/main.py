import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal
from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

DATA_DIR = Path(os.getenv("DATA_DIR", "/data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA_DIR / "milka_live.sqlite3"
ADMIN_TOKEN = os.getenv("ADMIN_TOKEN", "")
if len(ADMIN_TOKEN) < 32 or ADMIN_TOKEN == "replace-with-a-long-random-secret":
    raise RuntimeError("Set ADMIN_TOKEN to a random secret of at least 32 characters.")

app = FastAPI(title="Milka Live API", version="0.1.0")
bearer = HTTPBearer(auto_error=False)


@contextmanager
def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with db() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS clients (
            id TEXT PRIMARY KEY, name TEXT NOT NULL, protocol TEXT NOT NULL,
            note TEXT NOT NULL DEFAULT '', enabled INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL)""")


init_db()


def authorize(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)):
    if credentials is None or credentials.credentials != ADMIN_TOKEN:
        raise HTTPException(status_code=401, detail="Invalid or missing admin token")
    return True


class ClientIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    protocol: Literal["hysteria2", "vless", "wireguard"]
    note: str = Field(default="", max_length=300)


@app.get("/health")
def health():
    return {"status": "ok", "service": "milka-live"}


@app.get("/")
def dashboard():
    return FileResponse(Path(__file__).parent / "static" / "index.html")


@app.get("/api/clients")
def list_clients(_: bool = Depends(authorize)):
    with db() as conn:
        rows = conn.execute("SELECT * FROM clients ORDER BY created_at DESC").fetchall()
    return [dict(row) for row in rows]


@app.post("/api/clients", status_code=201)
def create_client(payload: ClientIn, _: bool = Depends(authorize)):
    client_id = str(uuid4())
    created_at = datetime.now(timezone.utc).isoformat()
    with db() as conn:
        conn.execute("INSERT INTO clients VALUES (?,?,?,?,1,?)",
                     (client_id, payload.name.strip(), payload.protocol,
                      payload.note.strip(), created_at))
        row = conn.execute("SELECT * FROM clients WHERE id=?", (client_id,)).fetchone()
    return dict(row)


@app.patch("/api/clients/{client_id}")
def update_client(client_id: str, payload: dict, _: bool = Depends(authorize)):
    allowed = {"name", "note", "enabled"}
    updates = {k: v for k, v in payload.items() if k in allowed}
    if not updates:
        raise HTTPException(status_code=400, detail="No valid fields to update")
    if "enabled" in updates:
        updates["enabled"] = int(bool(updates["enabled"]))
    assignments = ", ".join(f"{key}=?" for key in updates)
    with db() as conn:
        cur = conn.execute(f"UPDATE clients SET {assignments} WHERE id=?",
                           list(updates.values()) + [client_id])
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Client not found")
        row = conn.execute("SELECT * FROM clients WHERE id=?", (client_id,)).fetchone()
    return dict(row)


@app.delete("/api/clients/{client_id}", status_code=204)
def delete_client(client_id: str, _: bool = Depends(authorize)):
    with db() as conn:
        cur = conn.execute("DELETE FROM clients WHERE id=?", (client_id,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Client not found")
    return None
