"""
title: Planka Homelab
author: Franco
description: Gestiona proyectos, tableros Kanban, tarjetas, checklists y comentarios en Planka.
version: 1.0.0
requirements: requests
"""
import json
import unicodedata
import requests
from pydantic import BaseModel, Field


class Tools:
    class Valves(BaseModel):
        API_URL: str = Field(default="http://TU_IP_DE_PUCK:8000", description="URL base de la API de Puck")
        API_KEY: str = Field(default="tu_clave_bearer_para_la_api", description="API Key de Puck")

    def __init__(self):
        self.valves = self.Valves()

    def _headers(self) -> dict:
        token = self.valves.API_KEY.strip()
        if token and not token.lower().startswith("bearer "):
            token = f"Bearer {token}"
        return {"Authorization": token, "Content-Type": "application/json"}

    def _base_url(self) -> str:
        return self.valves.API_URL.rstrip("/")

    def _norm(self, texto: str) -> str:
        sin_tildes = "".join(c for c in unicodedata.normalize("NFKD", texto or "") if not unicodedata.combining(c))
        return sin_tildes.lower().strip()

    def _get_proyectos(self) -> list[dict]:
        r = requests.get(f"{self._base_url()}/planka/tableros", headers=self._headers(), timeout=10)
        r.raise_for_status()
        return r.json()

    def _get_tablero_por_id(self, board_id: str) -> dict:
        r = requests.get(f"{self._base_url()}/planka/tablero/{board_id}", headers=self._headers(), timeout=10)
        r.raise_for_status()
        return r.json()

    def _resolver_tablero(self, tablero: str = "") -> tuple[dict | None, str]:
        proyectos = self._get_proyectos()
        todos_tableros = []
        for p in proyectos:
            for t in p.get("tableros", []):
                todos_tableros.append({
                    "project_id": p["project_id"],
                    "proyecto": p["proyecto"],
                    "board_id": t["board_id"],
                    "nombre": t["nombre"],
                })
        if not todos_tableros:
            return None, "No hay tableros creados en Planka todavía."
        if not tablero.strip():
            return self._get_tablero_por_id(todos_tableros[0]["board_id"]), ""
        q = self._norm(tablero)
        for t in todos_tableros:
            if t["board_id"] == tablero.strip() or q in self._norm(t["nombre"]) or q in self._norm(t["proyecto"]):
                return self._get_tablero_por_id(t["board_id"]), ""
        disponibles = ", ".join(f"{t['nombre']} (proyecto {t['proyecto']})" for t in todos_tableros)
        return None, f"No encontré el tablero '{tablero}'. Disponibles: {disponibles}"

    def _resolver_columna(self, board_data: dict, columna: str) -> tuple[dict | None, str]:
        columnas = board_data.get("columnas", [])
        if not columnas:
            return None, f"El tablero '{board_data.get('tablero')}' no tiene columnas."
        q = self._norm(columna)
        for col in columnas:
            if col["list_id"] == columna.strip() or self._norm(col["columna"]) == q:
                return col, ""
        for col in columnas:
            if q in self._norm(col["columna"]):
                return col, ""
        disponibles = ", ".join(c["columna"] for c in columnas)
        return None, f"No encontré la columna '{columna}'. Columnas disponibles: {disponibles}"

    def _buscar_tarjeta(self, tarjeta: str, tablero: str = "") -> tuple[dict | None, dict | None, str]:
        q = self._norm(tarjeta)
        tableros_a_revisar = []
        if tablero.strip():
            board_data, err = self._resolver_tablero(tablero)
            if err:
                return None, None, err
            tableros_a_revisar.append(board_data)
        else:
            for p in self._get_proyectos():
                for t in p.get("tableros", []):
                    tableros_a_revisar.append(self._get_tablero_por_id(t["board_id"]))
        for board_data in tableros_a_revisar:
            for col in board_data.get("columnas", []):
                for card in col.get("tarjetas", []):
                    if card["card_id"] == tarjeta.strip() or q in self._norm(card["titulo"]):
                        return card, board_data, ""
        return None, None, f"No encontré ninguna tarjeta que coincida con '{tarjeta}'."

    def listar_tableros_planka(self) -> str:
        """
        Lista todos los proyectos y tableros Kanban disponibles en Planka con sus IDs.
        Úsala primero si necesitás saber qué proyectos o tableros existen.
        """
        try:
            return json.dumps(self._get_proyectos(), ensure_ascii=False)
        except Exception as e:
            return f"Error al listar tableros de Planka: {e}"

    def ver_tablero_planka(self, tablero: str = "") -> str:
        """
        Muestra todas las columnas, tarjetas, descripciones y checklists de un tablero de Planka.
        :param tablero: Nombre del tablero o proyecto, o su board_id. Si se deja vacío, muestra el tablero principal.
        """
        try:
            board_data, err = self._resolver_tablero(tablero)
            if err:
                return err
            return json.dumps(board_data, ensure_ascii=False)
        except Exception as e:
            return f"Error al consultar el tablero en Planka: {e}"

    def crear_tarjeta_planka(
            self,
            titulo: str,
            columna: str = "Backlog",
            tablero: str = "",
            descripcion: str = "",
            checklist: list[str] | None = None,
    ) -> str:
        """
        Crea una nueva tarjeta Kanban en Planka dentro de una columna, con descripción en
        Markdown y una checklist opcional de pasos.
        :param titulo: Título breve y claro de la tarjeta.
        :param columna: Nombre de la columna destino (ej: 'Backlog', 'En progreso', 'En revisión', 'Terminado'). Por defecto 'Backlog'.
        :param tablero: Nombre del tablero o proyecto. Si se deja vacío, usa el tablero principal.
        :param descripcion: Detalles técnicos, comandos o notas en formato Markdown.
        :param checklist: Lista opcional de strings con los pasos o subtareas de la tarjeta.
        """
        try:
            board_data, err = self._resolver_tablero(tablero)
            if err:
                return err
            col_data, err = self._resolver_columna(board_data, columna)
            if err:
                return err
            pasos_limpios = None
            if checklist:
                if isinstance(checklist, str):
                    try:
                        parsed = json.loads(checklist)
                        pasos_limpios = [str(x).strip() for x in parsed if str(x).strip()]
                    except Exception:
                        pasos_limpios = [
                            line.lstrip("-*•0123456789. ").strip()
                            for line in checklist.splitlines()
                            if line.strip()
                        ]
                elif isinstance(checklist, list):
                    pasos_limpios = [str(x).strip() for x in checklist if str(x).strip()]
            payload = {
                "list_id": col_data["list_id"],
                "titulo": titulo,
                "descripcion": descripcion,
                "checklist": pasos_limpios,
            }
            r = requests.post(f"{self._base_url()}/planka/crear", headers=self._headers(), json=payload, timeout=10)
            r.raise_for_status()
            res = r.json()
            return (
                f"Tarjeta creada en Planka: '{res.get('titulo')}' "
                f"(ID: {res.get('card_id')}) en el tablero '{board_data.get('tablero')}', "
                f"columna '{col_data.get('columna')}'."
            )
        except Exception as e:
            return f"Error al crear tarjeta en Planka: {e}"

    def mover_tarjeta_planka(self, tarjeta: str, columna_destino: str, tablero: str = "") -> str:
        """
        Mueve una tarjeta existente de Planka a otra columna del tablero.
        :param tarjeta: Título (o parte del título) de la tarjeta a mover, o su card_id.
        :param columna_destino: Nombre de la columna destino (ej: 'En progreso', 'En revisión', 'Terminado').
        :param tablero: Nombre del tablero donde buscar la tarjeta (opcional).
        """
        try:
            card, board_data, err = self._buscar_tarjeta(tarjeta, tablero)
            if err:
                return err
            col_dest, err = self._resolver_columna(board_data, columna_destino)
            if err:
                return err
            r = requests.post(
                f"{self._base_url()}/planka/mover",
                headers=self._headers(),
                json={"card_id": card["card_id"], "target_list_id": col_dest["list_id"]},
                timeout=10,
            )
            r.raise_for_status()
            return f"Tarjeta '{card['titulo']}' movida a '{col_dest['columna']}' en el tablero '{board_data['tablero']}'."
        except Exception as e:
            return f"Error al mover tarjeta en Planka: {e}"

    def comentar_tarjeta_planka(self, tarjeta: str, comentario: str, tablero: str = "") -> str:
        """
        Agrega un comentario o avance técnico en Markdown dentro de una tarjeta de Planka.
        :param tarjeta: Título (o parte del título) de la tarjeta, o su card_id.
        :param comentario: Texto del comentario en Markdown.
        :param tablero: Nombre del tablero donde buscar la tarjeta (opcional).
        """
        try:
            card, board_data, err = self._buscar_tarjeta(tarjeta, tablero)
            if err:
                return err
            r = requests.post(
                f"{self._base_url()}/planka/comentar",
                headers=self._headers(),
                json={"card_id": card["card_id"], "texto": comentario},
                timeout=10,
            )
            r.raise_for_status()
            return f"Comentario agregado en la tarjeta '{card['titulo']}' (tablero '{board_data['tablero']}')."
        except Exception as e:
            return f"Error al comentar tarjeta en Planka: {e}"
