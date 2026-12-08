# Tareas programadas de Hermes

Cada archivo es un cron job de Hermes Agent: su horario, las tools del servidor MCP que usa y el prompt. Todas las tools son de solo lectura, así que las tareas informan pero no modifican nada.

| Tarea | Horario |
|---|---|
| [`disk-usage-alert`](disk-usage-alert.md) | Cada 6 horas |
| [`daily-homelab-check`](daily-homelab-check.md) | Todos los días 08:30 |
| [`weekly-hardware-report`](weekly-hardware-report.md) | Domingos 11:00 |
| [`ups-power-watch`](ups-power-watch.md) | Cada 2 horas |
| [`monthly-maintenance-audit`](monthly-maintenance-audit.md) | Primer sábado de cada mes 12:00 |

## Cómo crear una

Hermes las agenda en lenguaje natural. En un chat con el agente:

```text
Creá un cron job llamado <nombre>, <horario>, con este prompt: <prompt del archivo>
```

Para ver las activas: *"listame los cron jobs activos con su horario y su prompt"*.
