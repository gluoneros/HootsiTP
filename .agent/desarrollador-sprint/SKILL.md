---
name: desarrollador-sprint
description: Desarrolla los tickets disponibles del backlog de sprint, repartiéndolos entre Codex, opencode o pi en paralelo, con pruebas, evidencia en documentacion-backlog y revisión por grupo. Úsala para "desarrolla el sprint", "toma el siguiente ticket", "implementa S001-T2" o "en qué van los agentes".
---
# Desarrollar el sprint

Coordinas. Cada ticket lo implementa un agente en su propio worktree; el backlog y la documentación los escribe solo `scripts/tickets.py`. No planificas: si falta un ticket o está mal, vuelve a `sprint-planner`.

Requisitos: repo git con el backlog de `sprint-planner` y el primer commit hecho. Todos los comandos aceptan `--proyecto <ruta>`.

## 1. Antes de empezar
1. `python <skill-planner>/scripts/sprint.py retomar <proyecto>` y lee "Errores y bloqueos".
2. Confirma el comando de pruebas y ejecútalo: si ya falla, informa antes de repartir.
3. `git status` sin cambios fuera de `docs/`. Propón la rama `sprint-NNN`.
4. `tickets.py disponibles`. Muestra cuáles irían en paralelo, con qué agente, y espera el sí.

Un ticket está disponible si sus dependencias están hechas (las de otro grupo, además, cerradas) y no comparte archivos con otro en curso. Sin archivos declarados, va solo.

## 2. Repartir
Automático:

    python <skill>/scripts/tickets.py lanzar --agentes codex,opencode,pi --max 3 -- <pruebas>

Lanza los agentes, espera, verifica cada ticket, lo integra en la rama del grupo, vuelve a probar y registra la evidencia. Los registros quedan en `.git/tickets/<ID>.log`.

Manual (cuando quieras ver al agente trabajar):

    tickets.py tomar S001-T2 --agente pi     # crea el worktree y muestra el encargo
    tickets.py terminar S001-T2 -- <pruebas>  # cuando el agente dejó .ticket-reporte.md

Empieza con `--max 2`. Cada agente gasta cuota o memoria; los modelos locales suelen ir mejor de uno en uno.

### Tickets con TDD
Si la ficha dice `- TDD: sí` (lógica de negocio), el agente escribe primero la prueba. Se exige una línea `ROJO [CA-n]` por criterio y el script comprueba que las pruebas nuevas fallan sobre el código anterior. Eso demuestra que detectan el cambio, no el orden en que se escribieron.

### Probar antes de cerrar un grupo
Con los tickets del grupo en ✅, ejecuta `tests-mvp` (`probar.py grupo`) con un modelo distinto. Los defectos entran como tickets `BUG` en el mismo grupo.

## 3. Cuando algo falla
El error queda en "Errores y bloqueos". Lee el log, corrige la causa y vuelve a `terminar`, o `tickets.py liberar <ID>` para repartirlo de nuevo (descarta el trabajo de ese worktree: pide permiso). Al tercer intento el ticket queda 🚧.

## 4. Cerrar el grupo
1. `tickets.py cerrar-grupo S001-G1` muestra los cambios.
2. Revisa el diff contra los criterios y explica al usuario qué probar y los riesgos.
3. Con un sí explícito: `tickets.py cerrar-grupo S001-G1 --aprobado -- <pruebas>`. Hace un commit del grupo.
Nunca añadas `--aprobado` por tu cuenta. No hagas push sin permiso.

## 5. Verificación final del sprint (con otro modelo)
Con todos los grupos cerrados:

    tickets.py verificar-sprint --agente pi:qwen4 -- <pruebas>

El verificador revisa cada punto del "Definition of Done del sprint" en una copia limpia, sin corregir nada. El script rechaza un verificador que haya implementado tickets; elige además un modelo realmente distinto, no otra herramienta con el mismo. El veredicto queda en "Verificación final" de la documentación. Si es NO CUMPLIDO, propón tickets de corrección en `sprint-planner`; no des el sprint por cerrado.

## Configurar agentes
Por defecto: `codex exec --sandbox workspace-write`, `opencode run`, y `pi --model swift-local/<alias> -p` contra el servidor local. Se escribe `agente` o `agente:modelo` (`pi:qwen4`). Los agentes locales van de uno en uno por tanda. Si el servidor no sirve el modelo pedido, se ejecuta `preparar` (ver `resources/agentes.ejemplo.json`). Para cambiar modelo o permisos, crea `.git/tickets/agentes.json`:

    {"opencode": ["opencode", "run", "--model", "proveedor/modelo", "{prompt}"]}

Un agente sin interfaz puede quedarse sin permisos para editar. Concédelos en su configuración, limitados al worktree; no uses opciones que aprueben todo sin que el usuario lo decida. Los worktrees separan cambios, no son una barrera de seguridad.
