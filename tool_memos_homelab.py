"""
title: Memos Homelab
author: Franco
description: Guarda y busca notas rápidas en Memos a través de la API de Puck.
version: 1.0.0
requirements: requests
"""
import requests
from pydantic import BaseModel, Field


class Tools:
    class Valves(BaseModel):
        PUCK_API_URL: str = Field(default="http://TU_IP_DE_PUCK:8000", description="URL base de la API de Puck")
        API_KEY: str = Field(default="tu_clave_bearer_para_la_api", description="Bearer token de Puck API")

    def __init__(self):
        self.valves = self.Valves()

    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self.valves.API_KEY}", "Content-Type": "application/json"}

    def crear_nota_memos(self, contenido: str, etiquetas: list[str] = []) -> str:
        """
        Guarda una nota privada, apunte o recordatorio en la aplicación web Memos.
        Usar cuando el usuario pida anotar algo en Memos.
        :param contenido: Texto de la nota a guardar.
        :param etiquetas: Lista opcional de etiquetas sin el símbolo # (ej: ["homelab", "idea"]).
        """
        try:
            r = requests.post(
                f"{self.valves.PUCK_API_URL}/memos/crear",
                headers=self._headers(),
                json={"contenido": contenido, "etiquetas": etiquetas},
                timeout=10,
            )
            r.raise_for_status()
            data = r.json()
            return f"Nota guardada en Memos (ID: {data.get('id')}): {data.get('contenido')}"
        except Exception as e:
            return f"Error al guardar nota en Memos: {e}"

    def buscar_notas_memos(self, limite: int = 10, buscar: str = "") -> str:
        """
        Busca o lista las últimas notas guardadas en la aplicación web Memos.
        :param limite: Cantidad máxima de notas a traer.
        :param buscar: Palabra clave opcional para filtrar notas.
        """
        try:
            r = requests.get(
                f"{self.valves.PUCK_API_URL}/memos/listar",
                headers=self._headers(),
                params={"limite": limite, "buscar": buscar},
                timeout=10,
            )
            r.raise_for_status()
            notas = r.json().get("notas", [])
            if not notas:
                return "No se encontraron notas en Memos."
            return "\n---\n".join(f"[{n['id']}] {n['contenido']}" for n in notas)
        except Exception as e:
            return f"Error al consultar Memos: {e}"
