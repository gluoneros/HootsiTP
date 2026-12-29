# Formato de tickets y verificación

## Elegir y retomar un ticket
Respeta el ID indicado y comprueba sus dependencias. Si piden el sprint completo, sigue la "Siguiente acción" del mapa.
Al retomar, continúa en el primer paso sin marcar, después de comprobar que los anteriores están de verdad en el repo.

## Ficha en el backlog

```markdown
### [S001-T2] Título breve
- Historia o requisito: HU-001, RF-002
- Cambio: resultado y componentes afectados
- Archivos: crear `src/a.py` · modificar `src/b.py` · pruebas `tests/test_a.py`
- Interfaces: recibe `...` de S001-T1; entrega `nombre(parametro: tipo) -> tipo` (o "Ninguna")
- Criterios de aceptación:
  - [ ] [CA-1] comportamiento observable
  - [ ] [CA-2] fallo o límite
- Pasos:
  - [ ] 1. Implementar ... en `src/a.py`
  - [ ] 2. Probar `test_...`: entrada ... → esperado ...
  - [ ] 3. Ejecutar la verificación y registrar la evidencia
- Verificación: `comando` → resultado esperado
```

Marca cada paso al terminarlo: es el punto de reanudación.

## Estados y evidencia
El backlog guarda el estado: `⬜ Pendiente`, `⏳ En progreso`, `🚧 Bloqueado`, `✅ Completado`.
La documentación guarda la evidencia, en "Registro de desarrollo por ticket":

```markdown
### [S001-T2] Título breve
- Implementación: resumen y rutas
- Evidencia: [CA-1] comando o procedimiento real → resultado observado
- Pendientes: criterio, causa y cómo desbloquearlo
- Revisión: hallazgos o feedback
```

Registra primero la evidencia y después el estado. Completado exige pasos y criterios marcados. Lo no comprobado se dice.
La aprobación del usuario se registra solo cuando ocurrió.

## Cierre de grupo
1. Compara el diff con el alcance y los criterios. Prueba la entrada habitual y los errores.
2. Ejecuta las pruebas después de la última corrección.
3. Pide revisión. Con el sí, un commit del grupo.
4. `sprint.py mapa` para actualizar el progreso.
