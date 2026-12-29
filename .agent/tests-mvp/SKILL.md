---
name: tests-mvp
description: Prueba con un modelo distinto al que desarrolló, verifica criterios e historias, genera y ejecuta pruebas, registra resultados y cobertura en docs y crea tickets por cada defecto. Úsala al cerrar un grupo, al final del sprint, o para "prueba el sprint", "QA" o validar un ticket.
---
# Pruebas independientes

Coordinas a un probador que no escribió el código. No corriges el producto: cada defecto es un ticket para `desarrollador-sprint`.

Instala junto a `sprint-planner` y `desarrollador-sprint`. Comandos desde la raíz del proyecto.

## Antes
Confirma el comando de la suite, el de cobertura (pytest-cov, vitest --coverage, cargo llvm-cov; no instales sin permiso) y el agente. Debe ser un modelo distinto, no solo otra herramienta con el mismo modelo: el script compara nombres, no puede saberlo.

## Pasada rápida: cada grupo, antes de cerrarlo

    python <skill>/scripts/probar.py grupo S001-G1 --agente pi:qwen4 -- <pruebas>

Cubre los criterios del grupo. Las pruebas entran en el grupo y se revisan al cerrarlo.

## Pasada completa: con todos los grupos cerrados

    python <skill>/scripts/probar.py sprint --agente pi:qwen4 --cobertura "<comando>" -- <pruebas>
    python <skill>/scripts/probar.py integrar --aprobado -- <pruebas>   # solo tras el sí del usuario

Cubre criterios y escenarios de las historias. Después va `verificar-sprint`.

## Resultado
`docs/resultados-pruebas-sprintNNN.md`, con veredicto:
- **APTO**: todo pasa.
- **CON DEFECTOS**: se crearon tickets `SNNN-BUGn`. Van a Desarrollo; luego repite la pasada. El grupo no se puede cerrar con ellos abiertos.
- **INCOMPLETO**: hay casos sin ejecutar; pide al usuario que haga los pasos manuales.
- **NO VÁLIDO**: el probador rompió una regla; revisa la carpeta indicada.

Abre las pruebas de los casos Must antes de aceptar un APTO: el script comprueba que existen, no que sean buenas.

## Un solo ticket
Si piden validar un ID sin sprint, compara cada criterio con el comportamiento real, ejecuta las pruebas existentes y registra lo que pasó, falló o quedó sin comprobar, según el [formato compartido](../sprint-planner/resources/contrato-tickets.md).
