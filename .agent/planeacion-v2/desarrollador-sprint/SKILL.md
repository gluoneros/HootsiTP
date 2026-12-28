---
name: desarrollador-sprint
description: Implementa o retoma tickets de un backlog de sprint Markdown. Úsala cuando el usuario pida programar un ticket, validar su implementación o ejecutar un sprint completo respetando dependencias y criterios de aceptación.
---

# Desarrollar tickets de un sprint

1. Localiza el backlog activo (`docs/sprints.md`) y ejecuta `python ../sprint-planner/scripts/sprint.py retomar <proyecto>`. Lee el ticket, sus criterios, dependencias, y la bitácora y errores de `documentacion-backlog-sprint[NNN].md`. Comprueba el estado del repo y de los cambios previos. Trabaja el ID pedido. Si el usuario autorizó un sprint completo, avanza por los tickets listos en orden de dependencias. Si el pedido abarca un ticket, termina ahí.
2. Identifica la entrada normal del cambio y las comprobaciones del proyecto. Para un bug, reproduce el fallo en un entorno seguro y rastrea la causa con evidencia.
3. Sigue los pasos de la ficha y marca cada uno al terminarlo. Implementa el cambio mínimo que cumple los criterios y sigue las convenciones del repositorio. Después de implementar, añade o ajusta las pruebas del ticket. Para cambios con efectos persistentes, considera reintentos, concurrencia y datos existentes. Si un paso no coincide con el código real, anótalo como hallazgo y pregunta antes de cambiar el plan.
4. Valida con las herramientas existentes. Aplica el procedimiento de comprobación de [tests-mvp](../tests-mvp/SKILL.md) cuando corresponda. Revisa primero el cumplimiento de los criterios y luego la calidad del diff. Si corriges un problema durante la revisión, repite las comprobaciones afectadas.
5. Registra la evidencia por ID en `documentacion-backlog-sprint[NNN].md` y después actualiza el estado en el backlog, según el [formato compartido](../sprint-planner/resources/contrato-tickets.md). Anota los intentos fallidos en "Errores y bloqueos" y, al terminar la sesión, una línea en "Bitácora".
6. Al cerrar un grupo, presenta los cambios y espera la revisión. Con un sí explícito, haz un commit del grupo. Luego ejecuta `sprint.py mapa`.

La revisión contigo o con terceros se registra cuando ocurre. Detén el avance si el usuario pidió aprobar cada ticket o si el siguiente paso requiere una decisión o autorización nueva.
