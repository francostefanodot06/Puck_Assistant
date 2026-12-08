# monthly-maintenance-audit

- **Horario:** Todos los sábados a las 12:00; solo ejecuta si el día del mes es del 1 al 7 (primer sábado)
- **Tools que usa:** `docker_estado`, `estado_backups_proxmox`, `estado_smart_discos`, `estado_hardware_temperaturas`
- **Qué hace:** Auditoría mensual de mantenimiento.

## Prompt

```text
Ejecutá un audit mensual: corré solo si hoy es sábado y el día del mes es del 1 al 7. Si no, no hagas nada.
Chequeá lo siguiente:
1. docker_estado → salud de Docker.
2. estado_backups_proxmox → estado de los backups de Proxmox.
3. estado_smart_discos
4. estado_hardware_temperaturas
```
