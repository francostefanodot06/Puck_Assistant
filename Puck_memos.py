"""Router de Puck para Memos (notas rápidas). Escribe SOLO en Memos, nunca en la infraestructura."""
import os
import requests
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

# Carga opcional de variables desde un .env (sin pisar las ya definidas en el entorno)
ENV_FILE = os.environ.get("PUCK_ENV_FILE", os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))
if os.path.exists(ENV_FILE):
    for linea in open(ENV_FILE, encoding="utf-8"):
        if "=" in linea and not linea.strip().startswith("#"):
            k, v = linea.strip().split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())

MEMOS_URL = os.environ.get("MEMOS_URL", "http://IP_DE_MEMOS:5230").rstrip("/")
MEMOS_TOKEN = os.environ.get("MEMOS_TOKEN", "")

router = APIRouter(prefix="/memos", tags=["memos"])


class NotaIn(BaseModel):
    contenido: str
    etiquetas: list[str] = []


def _headers():
    if not MEMOS_TOKEN:
        raise HTTPException(status_code=500, detail="MEMOS_TOKEN no configurado")
    return {"Authorization": f"Bearer {MEMOS_TOKEN}", "Content-Type": "application/json"}


def crear_nota_memos(contenido: str, etiquetas: list[str] | None = None) -> dict:
    """Función reutilizable desde otros módulos (ej. puck_extra.py)."""
    texto = contenido.strip()
    if etiquetas:
        tags = " ".join(f"#{t.lstrip('#')}" for t in etiquetas if t.strip())
        if tags:
            texto = f"{texto}\n\n{tags}"
    r = requests.post(f"{MEMOS_URL}/api/memos", headers=_headers(),
                      json={"content": texto, "visibility": "PRIVATE"}, timeout=10)
    r.raise_for_status()
    d = r.json()
    return {"status": "ok", "id": d.get("name"), "contenido": d.get("content")}


@router.post("/crear", summary="Guarda una nota privada o recordatorio en Memos")
def api_crear_nota(nota: NotaIn):
    try:
        return crear_nota_memos(nota.contenido, nota.etiquetas)
    except requests.RequestException as e:
        raise HTTPException(status_code=502, detail=f"Error Memos: {e}")


@router.get("/listar", summary="Lista o filtra las últimas notas guardadas en Memos")
def api_listar_notas(limite: int = 10, buscar: str = ""):
    try:
        r = requests.get(f"{MEMOS_URL}/api/memos", headers=_headers(), params={"pageSize": limite}, timeout=10)
        r.raise_for_status()
        filtro = buscar.lower().strip()
        notas = [
            {"id": m.get("name"), "fecha": m.get("createTime"), "contenido": m.get("content", "")}
            for m in r.json().get("memos", [])
            if not filtro or filtro in m.get("content", "").lower()
        ]
        return {"total": len(notas), "notas": notas}
    except requests.RequestException as e:
        raise HTTPException(status_code=502, detail=f"Error Memos: {e}")


@router.get("/resumen", summary="Resumen numérico de notas (para widgets de Homepage)")
def resumen_memos():
    try:
        r = requests.get(f"{MEMOS_URL}/api/memos", headers=_headers(), params={"pageSize": 1000}, timeout=10)
        r.raise_for_status()
        memos = r.json().get("memos", [])
        privadas = sum(1 for m in memos if m.get("visibility") == "PRIVATE")
        return {"total": len(memos), "privadas": privadas}
    except requests.RequestException as e:
        raise HTTPException(status_code=502, detail=f"Error Memos: {e}")
