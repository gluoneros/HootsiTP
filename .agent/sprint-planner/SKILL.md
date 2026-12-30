---
name: sprint-planner
description: Lee la documentación, las historias de usuario y el código de un proyecto y planifica un sprint en docs/ con un backlog detallado y retomable (tickets con pasos) y su documentación (hallazgos, decisiones y progreso). Úsala para planificar o replanificar funcionalidades, bugs, rendimiento o deuda técnica, para "en qué quedamos" y para cerrar un sprint.
---

# Planificar un sprint

El backlog debe permitir que otro agente, sin esta conversación, sepa qué hacer ahora. Planificas; no escribes código.

## Archivos (todos en docs/, sin subcarpetas)

| Archivo | Contenido |
|---|---|
| `sprints.md` | Lista de sprints, cuál está activo y requisitos sin planificar |
| `backlog-sprint[NNN].md` | Qué hacer y en qué estado está. **Única fuente del estado** |
| `documentacion-backlog-sprint[NNN].md` | Hallazgos, decisiones, progreso y errores. No repite estados |

## 0. Retomar
Si ya hay sprint activo: `python <skill>/scripts/sprint.py retomar <proyecto>`, lee la "Bitácora" y "Errores" de su documentación y comprueba `git status`. Si el repo contradice el backlog, dilo antes de seguir.

## 1. Leer
1. `docs/spec.md`, `docs/historias_usuario.md`, `docs/arquitectura.md`, `docs/brechas.md`, `README`, backlogs anteriores y el último `docs/postmortem-sprint*.md`. Cada ajuste crítico (`A001-1`) entra como ticket que lo cita, o va a "Sin planificar" con la razón que apruebe el usuario; propón los deseables y optimizaciones que quepan.
2. El código que toca el objetivo: confirma rutas, nombres, firmas y el comando de pruebas. No planifiques sobre archivos que no abriste.
3. Anota cada hallazgo **en el momento** en la documentación (no al final), con evidencia `ruta:línea` o salida.
Si faltan historias o arquitectura, dilo y propón documentarlas; si el usuario sigue, márcalo como supuesto.

## 2. Acordar (una pregunta por mensaje, solo lo que falte)
Objetivo y tipo de sprint, fecha de inicio, duración y capacidad. Sin velocidad histórica, la estimación es preliminar.
Las decisiones que cambian el plan las toma el usuario: 2-3 opciones y tu recomendación. Regístralas como `DEC-01`.

## 3. Dividir
- Lee la plantilla del tipo en `resources/` y el [formato de tickets](resources/contrato-tickets.md).
- Grupos (`S001-G1`): hitos demostrables, con 2-5 tickets. Se revisa y se hace commit al cerrar cada grupo.
- Ticket: un resultado que se puede probar. Más de 8 SP se divide.
- Primero un flujo de extremo a extremo; después se amplía. Lo incierto, antes: un ticket de investigación con la pregunta que responde.
- Cada ticket lleva ficha completa con pasos. Las pruebas van después de implementar, dentro del mismo ticket.
- Lo que no cabe va a `sprints.md`, sección "Sin planificar", con su razón.

- Tickets de lógica de negocio (reglas, cálculos, permisos, transformaciones): añade `- TDD: sí` a la ficha. Interfaz, configuración y documentación no lo llevan.
- Los tickets `BUG` que crean las pruebas no cuentan en la capacidad planificada; indícalos aparte al cerrar.

Nada de "TBD", "manejar errores" o "añadir validaciones" sin decir cuáles. Si no sabes una ruta o firma, escribe "Por confirmar en el paso N" y haz de ese paso la confirmación.

### Definition of Done del sprint
El backlog **termina** con esta sección, acordada con el usuario:

```markdown
## Definition of Done del sprint
- [ ] DOD-1: la suite completa pasa → `comando` → exit 0
- [ ] DOD-2: HU-001 funciona de principio a fin → prueba o pasos → resultado esperado
```
Entre 3 y 8 puntos comprobables: objetivo del sprint, historias Must, errores importantes, seguridad básica (sin secretos versionados) y documentación al día. Cada uno dice cómo comprobarlo. Las casillas las marca solo la verificación final. No incluyas puntos sobre la propia verificación, el postmortem o el cierre: no pueden cumplirse antes de verificar.

## 4. Revisar
1. `python <skill>/scripts/sprint.py mapa <proyecto>` escribe el mapa de progreso.
2. `python <skill>/scripts/sprint.py revisar <proyecto>` y corrige.
3. Relee como el ejecutor: ¿cada paso admite una sola interpretación razonable? ¿Los nombres coinciden entre tickets?
4. "Puntos de atención": hasta 5 entradas o fallos que las historias implican y ningún ticket prueba; añade la prueba al ticket que corresponda.
5. Muestra grupos, decisiones, riesgos y lo que quedó fuera. Espera aprobación; luego `desarrollador-sprint`.

## Durante y al cerrar
- Cambios de alcance: se anotan como decisión, con el motivo, antes de tocar el backlog. No reutilices IDs.
- Al cerrar: completa "Cierre", anota SP terminados en `sprints.md` y vuelve a priorizar lo pendiente. Los sprints cerrados no se reescriben.
- Para un MVP desde cero, usa [planificador-mvp](../planificador-mvp/SKILL.md).

## Plantillas
Funcionalidad, bugs, optimización, deuda técnica e híbrido: `resources/plantilla-backlog*.md`.
Documentación: `resources/plantilla-documentacion-backlog.md`. Mapa de sprints: `resources/plantilla-sprints.md`.
