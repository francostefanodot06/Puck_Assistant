"""Router de Puck para Planka v2 (tableros Kanban). Escribe SOLO en Planka, nunca en la infraestructura."""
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

PLANKA_URL = os.environ.get("PLANKA_URL", "http://127.0.0.1:3005").rstrip("/")
PLANKA_USER = os.environ.get("PLANKA_USER", "")
PLANKA_PASSWORD = os.environ.get("PLANKA_PASSWORD", "")

router = APIRouter(prefix="/planka", tags=["planka"])
_TOKEN_CACHE: dict[str, str] = {}


class CrearTarjeta(BaseModel):
    list_id: str
    titulo: str
    descripcion: str = ""
    checklist: list[str] | None = None


class MoverTarjeta(BaseModel):
    card_id: str
    target_list_id: str


class ComentarTarjeta(BaseModel):
    card_id: str
    texto: str


def _login() -> str:
    if not PLANKA_USER or not PLANKA_PASSWORD:
        raise HTTPException(status_code=500, detail="PLANKA_USER o PLANKA_PASSWORD no configurados")
    r = requests.post(f"{PLANKA_URL}/api/access-tokens",
                      json={"emailOrUsername": PLANKA_USER, "password": PLANKA_PASSWORD}, timeout=10)
    r.raise_for_status()
    token = r.json()["item"]
    _TOKEN_CACHE["token"] = token
    return token


def _request(method: str, path: str, json_data: dict | None = None) -> dict:
    token = _TOKEN_CACHE.get("token") or _login()
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    r = requests.request(method, f"{PLANKA_URL}/api{path}", headers=headers, json=json_data, timeout=10)
    if r.status_code == 401:  # token vencido: se renueva solo
        token = _login()
        headers["Authorization"] = f"Bearer {token}"
        r = requests.request(method, f"{PLANKA_URL}/api{path}", headers=headers, json=json_data, timeout=10)
    if not r.ok:
        raise HTTPException(status_code=r.status_code, detail=f"Planka API ({r.status_code}): {r.text}")
    return r.json() if r.content else {}


@router.get("/tableros", summary="Lista todos los proyectos y tableros Kanban disponibles en Planka")
def listar_tableros():
    try:
        data = _request("GET", "/projects")
        boards_by_project: dict[str, list[dict]] = {}
        for b in data.get("included", {}).get("boards", []):
            boards_by_project.setdefault(b["projectId"], []).append({"board_id": b["id"], "nombre": b["name"]})
        return [
            {"project_id": p["id"], "proyecto": p["name"], "tableros": boards_by_project.get(p["id"], [])}
            for p in data.get("items", [])
        ]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Error Planka: {e}")


@router.get("/tablero/{board_id}", summary="Muestra las columnas, tarjetas y checklists de un tablero de Planka")
def ver_tablero(board_id: str):
    try:
        data = _request("GET", f"/boards/{board_id}")
        inc = data.get("included", {})
        # Planka v2 devuelve listas internas (archive/trash) con position null: se ignoran
        raw_lists = [
            lst for lst in inc.get("lists", [])
            if lst.get("type") not in ("archive", "trash") and lst.get("position") is not None
        ]
        lists = sorted(raw_lists, key=lambda x: x.get("position") or 0)
        cards = sorted(inc.get("cards", []), key=lambda x: x.get("position") or 0)
        tasks_by_tl: dict[str, list[dict]] = {}
        for t in inc.get("tasks", []):
            tasks_by_tl.setdefault(t["taskListId"], []).append(
                {"task_id": t["id"], "nombre": t["name"], "completada": t.get("isCompleted", False)})
        tl_by_card: dict[str, list[dict]] = {}
        for tl in inc.get("taskLists", []):
            tl_by_card.setdefault(tl["cardId"], []).append(
                {"checklist_id": tl["id"], "titulo": tl["name"], "tareas": tasks_by_tl.get(tl["id"], [])})
        cards_by_list: dict[str, list[dict]] = {}
        for c in cards:
            cards_by_list.setdefault(c["listId"], []).append({
                "card_id": c["id"],
                "titulo": c["name"],
                "descripcion": c.get("description") or "",
                "vencimiento": c.get("dueDate"),
                "checklists": tl_by_card.get(c["id"], []),
            })
        return {
            "board_id": data["item"]["id"],
            "tablero": data["item"]["name"],
            "columnas": [
                {"list_id": lst["id"], "columna": lst["name"], "tarjetas": cards_by_list.get(lst["id"], [])}
                for lst in lists
            ],
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Error Planka: {e}")


@router.post("/crear", summary="Crea una nueva tarjeta en una columna de Planka con descripción y checklist opcional")
def crear_tarjeta(datos: CrearTarjeta):
    try:
        card_payload: dict = {"name": datos.titulo, "position": 65535, "type": "project"}
        if datos.descripcion and datos.descripcion.strip():
            card_payload["description"] = datos.descripcion.strip()
        card = _request("POST", f"/lists/{datos.list_id}/cards", card_payload)["item"]
        if datos.checklist:
            tl = _request("POST", f"/cards/{card['id']}/task-lists", {"name": "Pasos", "position": 65535})["item"]
            for idx, paso in enumerate(datos.checklist, start=1):
                _request("POST", f"/task-lists/{tl['id']}/tasks", {"name": paso, "position": 65535 * idx})
        return {"status": "ok", "card_id": card["id"], "titulo": card["name"], "list_id": datos.list_id}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Error Planka: {e}")


@router.post("/mover", summary="Mueve una tarjeta de Planka a otra columna del tablero")
def mover_tarjeta(datos: MoverTarjeta):
    try:
        card = _request("PATCH", f"/cards/{datos.card_id}",
                        {"listId": datos.target_list_id, "position": 65535})["item"]
        return {"status": "ok", "card_id": card["id"], "titulo": card["name"], "nueva_list_id": card["listId"]}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Error Planka: {e}")


@router.post("/comentar", summary="Agrega un comentario en una tarjeta de Planka")
def comentar_tarjeta(datos: ComentarTarjeta):
    try:
        comment = _request("POST", f"/cards/{datos.card_id}/comments", {"text": datos.texto})["item"]
        return {"status": "ok", "comment_id": comment["id"], "card_id": datos.card_id}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Error Planka: {e}")
