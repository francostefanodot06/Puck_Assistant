#!/usr/bin/env python3
"""MCP de Puck para Hermes: envuelve la API del homelab (solo lectura, stdio).

La clave se lee de ~/.puck_mcp_key (chmod 600), nunca va en este archivo.
Variables opcionales:
  PUCK_API_URL        URL de la API de Puck (por defecto http://localhost:8000)
  PUCK_MCP_KEY_FILE   ruta del archivo con la clave (por defecto ~/.puck_mcp_key)
"""
import os
from pathlib import Path

import requests
from fastmcp import FastMCP

BASE = os.environ.get("PUCK_API_URL", "http://localhost:8000")
KEY_FILE = os.environ.get("PUCK_MCP_KEY_FILE", "~/.puck_mcp_key")
KEY = Path(KEY_FILE).expanduser().read_text().strip()

S = requests.Session()
S.headers["Authorization"] = f"Bearer {KEY}"

mcp = FastMCP("puck-homelab")
RO = {"readOnlyHint": True}


def _get(path: str, params: dict | None = None, timeout: int = 15) -> str:
    try:
        r = S.get(f"{BASE}{path}", params=params, timeout=timeout)
        if r.status_code == 200:
            return r.json().get("mensaje", r.text)
        if r.status_code == 401:
            return "Error de autenticación con la API de Puck."
        return f"Error {r.status_code}: {r.text[:300]}"
    except Exception as e:
        return f"Fallo de red: {e}"


@mcp.tool(annotations=RO)
def resumen_homelab() -> str:
    """Reporte general y rápido de todo el homelab."""
    return _get("/homelab/resumen", timeout=40)


@mcp.tool(annotations=RO)
def listar_maquinas_virtuales() -> str:
    """Lista las VMs y los LXC de Proxmox con su estado."""
    return _get("/proxmox/vms")


@mcp.tool(annotations=RO)
def consultar_proxmox() -> str:
    """Estado del servidor Proxmox: CPU, RAM y almacenamiento."""
    return _get("/proxmox/estado")


@mcp.tool(annotations=RO)
def estado_backups_proxmox() -> str:
    """Historial y estado de los últimos backups de Proxmox."""
    return _get("/proxmox/backups")


@mcp.tool(annotations=RO)
def estado_smart_discos() -> str:
    """Salud SMART de los discos físicos."""
    return _get("/proxmox/discos")


@mcp.tool(annotations=RO)
def estado_hardware_temperaturas() -> str:
    """Temperaturas (CPU, NVMe, discos) y estado del UPS."""
    return _get("/hardware/estado")


@mcp.tool(annotations=RO)
def docker_estado() -> str:
    """Estado en vivo de los contenedores Docker (caídas o reinicios)."""
    return _get("/docker/estado")


@mcp.tool(annotations=RO)
def consultar_grafana() -> str:
    """Alertas activas en Prometheus/Grafana."""
    return _get("/grafana/estado")


@mcp.tool(annotations=RO)
def listar_servicios_con_logs() -> str:
    """Servicios y contenedores que tienen logs en Loki."""
    return _get("/loki/servicios")


@mcp.tool(annotations=RO)
def consultar_logs(servicio: str, minutos: int = 15, solo_errores: bool = True) -> str:
    """Logs de un servicio puntual. Primero listá los servicios para usar el nombre exacto."""
    return _get(
        "/loki/logs",
        {"servicio": servicio, "minutos": minutos, "solo_errores": solo_errores},
        timeout=20,
    )


@mcp.tool(annotations=RO)
def revisar_todos_los_logs(minutos: int = 15, solo_errores: bool = True) -> str:
    """Busca errores recientes en los logs de todos los contenedores."""
    return _get(
        "/loki/todos", {"minutos": minutos, "solo_errores": solo_errores}, timeout=60
    )


@mcp.tool(annotations=RO)
def estado_descargas_arr() -> str:
    """Estado del stack de descargas (Radarr, Sonarr, Prowlarr, Bazarr, qBittorrent)."""
    return _get("/homelab/arr")


@mcp.tool(annotations=RO)
def consultar_actualizaciones() -> str:
    """Registros de Watchtower: actualizaciones recientes de contenedores."""
    return _get("/homelab/actualizaciones")


@mcp.tool(annotations=RO)
def novedades_jellyfin(limite: int = 10) -> str:
    """Últimas películas y episodios agregados a Jellyfin."""
    return _get("/multimedia/novedades", {"limite": limite})


@mcp.tool(annotations=RO)
def ver_incidencias_abiertas() -> str:
    """Incidencias activas guardadas en la memoria de Puck."""
    return _get("/incidencias/abiertas")


if __name__ == "__main__":
    mcp.run()