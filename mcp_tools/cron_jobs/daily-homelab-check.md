# daily-homelab-check

- **Horario:** Todos los días a las 08:30
- **Tools que usa:** `resumen_homelab`, `docker_estado`, `estado_backups_proxmox`
- **Qué hace:** Resumen diario del homelab; avisa solo si hay algo para reportar.

## Prompt

```text
Chequeá los siguientes items del homelab y mandá un resumen corto por acá (solo si hay algo para reportar):
1. resumen_homelab → estado general.
2. docker_estado → contenedores caídos, unhealthy o en reinicio.
3. estado_backups_proxmox → resultado de los últimos backups.
```
