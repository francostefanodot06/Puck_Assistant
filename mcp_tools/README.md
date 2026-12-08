# mcp_tools

Servidor MCP de **solo lectura** que expone la API de Puck como tools para un agente compatible con MCP (en este proyecto, Hermes Agent). Corre por stdio: el agente lo lanza como subproceso.

## Tools (15)

| Área | Tools |
|---|---|
| Homelab | `resumen_homelab`, `estado_descargas_arr`, `consultar_actualizaciones`, `novedades_jellyfin` |
| Proxmox | `listar_maquinas_virtuales`, `consultar_proxmox`, `estado_backups_proxmox`, `estado_smart_discos` |
| Hardware | `estado_hardware_temperaturas` |
| Docker | `docker_estado` |
| Observabilidad | `consultar_grafana`, `listar_servicios_con_logs`, `consultar_logs`, `revisar_todos_los_logs` |
| Memoria de Puck | `ver_incidencias_abiertas` |

Todas llevan `readOnlyHint`: ninguna modifica nada en la infraestructura.

## Uso

```bash
pip install -r requirements.txt
echo "TU_CLAVE_DE_LA_API" > ~/.puck_mcp_key && chmod 600 ~/.puck_mcp_key
export PUCK_API_URL="http://IP_DE_PUCK:8000"
python puck_mcp.py
```

La clave nunca va en el código: se lee del archivo `~/.puck_mcp_key` (o de la ruta en `PUCK_MCP_KEY_FILE`).

## Ejemplo: tareas programadas en Hermes

Hermes puede agendar prompts en lenguaje natural (cron jobs) que usan estas tools y mandan el resultado al canal configurado. Son las que corren en este homelab:

| Tarea | Horario | Qué revisa | Tools que usa |
|---|---|---|---|
| `disk-usage-alert` | Cada 6 horas | Uso de disco en ambos nodos | `consultar_proxmox` |
| `daily-homelab-check` | Todos los días 08:30 | Resumen corto del homelab; avisa solo si hay algo para reportar | `resumen_homelab`, `docker_estado`, `estado_backups_proxmox` |
| `weekly-hardware-report` | Domingos 11:00 | Salud SMART de los discos, temperaturas y UPS | `estado_smart_discos`, `estado_hardware_temperaturas` |
| `ups-power-watch` | Cada 2 horas | Temperaturas y estado del UPS | `estado_hardware_temperaturas` |
| `monthly-maintenance-audit` | Primer sábado de cada mes 12:00 | Docker, backups de Proxmox, SMART y temperaturas | `docker_estado`, `estado_backups_proxmox`, `estado_smart_discos`, `estado_hardware_temperaturas` |

Como las tools son de solo lectura, una tarea programada puede informar pero no modificar nada.

El prompt de cada tarea está en [`cron_jobs/`](cron_jobs/).
