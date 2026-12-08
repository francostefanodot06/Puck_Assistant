"""
title: Vikunja Homelab
author: Franco
description: Crea, lista y completa tareas pendientes en Vikunja a través de la API de Puck.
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

    def crear_tarea_vikunja(self, titulo: str, descripcion: str = "", prioridad: int = 3) -> str:
        """
        Crea una tarea pendiente en Vikunja (gestor de tareas/proyectos).
        Usar cuando el usuario pida agendar una tarea, pendiente o to-do.
        :param titulo: Título breve de la tarea.
        :param descripcion: Detalle opcional de la tarea.
        :param prioridad: Nivel de prioridad de 1 (baja) a 5 (urgente), por defecto 3.
        """
        try:
            r = requests.post(
                f"{self.valves.PUCK_API_URL}/vikunja/crear",
                headers=self._headers(),
                json={"titulo": titulo, "descripcion": descripcion, "prioridad": prioridad},
                timeout=10,
            )
            r.raise_for_status()
            d = r.json()
            return f"Tarea creada en Vikunja (ID #{d.get('id')}): {d.get('titulo')}"
        except Exception as e:
            return f"Error al crear tarea en Vikunja: {e}"

    def listar_tareas_vikunja(self, limite: int = 15) -> str:
        """Lista las tareas pendientes (no completadas) en Vikunja."""
        try:
            r = requests.get(
                f"{self.valves.PUCK_API_URL}/vikunja/listar",
                headers=self._headers(),
                params={"limite": limite},
                timeout=10,
            )
            r.raise_for_status()
            tareas = r.json().get("tareas", [])
            if not tareas:
                return "No tenés tareas pendientes en Vikunja."
            return "\n".join(f"- [#{t['id']}] {t['titulo']} (Prioridad: {t['prioridad']})" for t in tareas)
        except Exception as e:
            return f"Error al listar tareas de Vikunja: {e}"

    def completar_tarea_vikunja(self, tarea_id: int) -> str:
        """
        Marca una tarea de Vikunja como realizada/completada usando su ID numérico.
        :param tarea_id: ID de la tarea (ej: 1).
        """
        try:
            r = requests.post(
                f"{self.valves.PUCK_API_URL}/vikunja/completar/{tarea_id}",
                headers=self._headers(),
                timeout=10,
            )
            r.raise_for_status()
            d = r.json()
            return f"Tarea #{d.get('id')} ({d.get('titulo')}) marcada como completada en Vikunja."
        except Exception as e:
            return f"Error al completar tarea en Vikunja: {e}"
