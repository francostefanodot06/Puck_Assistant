"""Router de Puck para Vikunja (tareas pendientes). Escribe SOLO en Vikunja, nunca en la infraestructura."""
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

VIKUNJA_URL = os.environ.get("VIKUNJA_URL", "http://IP_DE_VIKUNJA:3456").rstrip("/")
VIKUNJA_TOKEN = os.environ.get("VIKUNJA_TOKEN", "")

router = APIRouter(prefix="/vikunja", tags=["vikunja"])


class TareaIn(BaseModel):
    titulo: str
    descripcion: str = ""
    proyecto_id: int = 1
    prioridad: int = 3


def _headers():
    if not VIKUNJA_TOKEN:
        raise HTTPException(status_code=500, detail="VIKUNJA_TOKEN no configurado")
    return {"Authorization": f"Bearer {VIKUNJA_TOKEN}", "Content-Type": "application/json"}


@router.post("/crear", summary="Crea una tarea pendiente en Vikunja")
def api_crear_tarea(t: TareaIn):
    try:
        r = requests.put(f"{VIKUNJA_URL}/api/v1/projects/{t.proyecto_id}/tasks", headers=_headers(),
                         json={"title": t.titulo, "description": t.descripcion, "priority": t.prioridad}, timeout=10)
        r.raise_for_status()
        d = r.json()
        return {"status": "ok", "id": d.get("id"), "titulo": d.get("title")}
    except requests.RequestException as e:
        raise HTTPException(status_code=502, detail=f"Error Vikunja: {e}")


@router.get("/listar", summary="Lista tareas pendientes en Vikunja")
def api_listar_tareas(limite: int = 15):
    try:
        r = requests.get(f"{VIKUNJA_URL}/api/v1/tasks", headers=_headers(),
                         params={"filter": "done = false", "per_page": limite}, timeout=10)
        r.raise_for_status()
        tareas = [
            {"id": x.get("id"), "titulo": x.get("title"), "prioridad": x.get("priority"), "vence": x.get("due_date")}
            for x in (r.json() or [])
        ]
        return {"total": len(tareas), "tareas": tareas}
    except requests.RequestException as e:
        raise HTTPException(status_code=502, detail=f"Error Vikunja: {e}")


@router.post("/completar/{tarea_id}", summary="Marca una tarea de Vikunja como completada")
def api_completar_tarea(tarea_id: int):
    try:
        r = requests.post(f"{VIKUNJA_URL}/api/v1/tasks/{tarea_id}", headers=_headers(), json={"done": True}, timeout=10)
        r.raise_for_status()
        d = r.json()
        return {"status": "ok", "id": d.get("id"), "titulo": d.get("title"), "done": d.get("done")}
    except requests.RequestException as e:
        raise HTTPException(status_code=502, detail=f"Error Vikunja: {e}")
