---
name: postmortem
description: Cierra un sprint después de las pruebas y el Definition of Done, con un postmortem en docs/ (qué funcionó, qué no, y ajustes críticos, deseables y optimizaciones para el próximo sprint). Úsala con "cerremos el sprint", "haz el postmortem", "retrospectiva" o tras verificar-sprint.
---
# Postmortem del sprint

Sin culpables: se analiza el proceso y el producto. No corriges código ni planificas el siguiente sprint.

## Requisito
`tickets.py verificar-sprint` ya ejecutado. Con veredicto distinto de CUMPLIDO el postmortem se hace igual, pero el sprint no se cierra.

## 1. Reunir datos
    python <skill>/scripts/postmortem.py datos <proyecto>
Crea `docs/postmortem-sprintNNN.md` con las cifras. No las cambies a mano.

## 2. Investigar
Lee "Errores y bloqueos", "Decisiones" y el registro de `documentacion-backlog`, `resultados-pruebas` y `git log`.
Pregunta al usuario, de una en una: ¿qué te funcionó? y ¿qué te frustró o te hizo perder tiempo?
En cada problema, busca la causa preguntando "por qué" hasta llegar a algo que se pueda cambiar (ficha, prompt, prueba, herramienta, forma de trabajar).

## 3. Escribir
- **Funcionó / No funcionó:** hechos con evidencia (ticket, defecto, archivo o respuesta del usuario).
- **Críticos:** sin ellos el próximo sprint repetirá un fallo o hay riesgo de seguridad o datos. Máximo 3.
- **Deseables:** mejoran calidad o comodidad. **Optimizaciones:** menos tiempo, coste o tokens, o más rendimiento.
Cada acción: ID, qué cambiar, causa que ataca y cómo se sabrá que funcionó. Nada de "mejorar la calidad".
Si hubo un postmortem anterior, di cuáles de sus críticos se cumplieron.

## 4. Revisar y cerrar
    python <skill>/scripts/postmortem.py revisar <proyecto>
Muestra los críticos y espera la aprobación. Con el sí:
    python <skill>/scripts/postmortem.py cerrar <proyecto> --aprobado
Siguiente: `sprint-planner`, que debe recoger los críticos.
