# Postmortem — Sprint 001
Fecha: 2026-12-29 · Estado: borrador (reconstruido desde la documentación, resultados y git; no se ejecutó `tickets.py verificar-sprint` en el cierre original)

## Resultado
| Métrica | Valor |
|---|---|
| Veredicto del DoD | sin verificación final registrada (los 4 DOD quedaron sin marcar en el backlog) |
| DoD cumplido | 0/4 marcados formalmente; verificación manual posterior: suite 155 passed / 2 skipped y `/health` 200 con Compose |
| Tickets planificados terminados | 9/9 (+1 BUG) |
| SP terminados / planificados | 29/29 (+2 SP del BUG) |
| Defectos hallados por pruebas | 1 (S001-BUG1 / D-001) |
| Intentos fallidos | 3 |
| Tickets con reintentos | S001-T1 (1), S001-T7 (1), S001-T8 (1) |
| Tickets por agente | codex: 7, opencode: 2 (bugs no incluidos) |
| Cobertura final | no medida |

## Pasadas de pruebas
- Pruebas de sprint por opencode `github-copilot/claude-sonnet-4.6`: NO VÁLIDO
- Pruebas de sprint por opencode `deepseek/deepseek-v4-pro`: CON DEFECTOS (D-001)
- Suite local final: `155 passed, 2 skipped` (los 2 skipped requieren PostgreSQL real vía `TEST_DATABASE_URL`, incluido ESC-009)

## Lo que funcionó
- La separación en archivos disjuntos por ticket permitió ejecutar en paralelo T2/T3, T5/T6/T7 y completar los 29 SP planificados el mismo día.
- El contrato de API REST (`/api/v1/*`), los errores JSON uniformes y el patrón de servicios (`hootsitp/services/movements.py`) se reutilizaron sin conflictos; el flujo de mercancía quedó cubierto con pruebas transaccionales.
- La suite independiente del probador (`tests/test_sprint001_tester.py`) detectó el defecto real D-001 (PATCH de artículos fuera de contrato) y su corrección `S001-BUG1` quedó integrada con prueba de regresión.
- La revisión de seguridad posterior corrigió dependencias vulnerables y documentó los falsos positivos; los controles automáticos quedaron en OK.

## Lo que no funcionó
- El comando `pytest -q` fallaba en el entorno local por el plugin global `pytest-playwright` sin `greenlet`; cada agente usó una variante distinta (`-p no:playwright`, `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`, `PYTHONPATH=.`) y hubo 3 reintentos (T1, T7, T8).
- El Sprint 001 se marcó "Completado" sin ejecución formal de `tickets.py verificar-sprint`, sin marcar los DOD y sin postmortem; `sprint.py revisar` detecta un DOD sin forma de comprobarlo (`→`).
- `docker compose up --build` no crea el esquema ni un usuario inicial: hubo que ejecutar `db.create_all()` y crear el admin a mano dentro del contenedor; ESC-011 no quedó cubierto y el MVP no arrancaba usable desde cero.
- El alcance web quedó reducido a `/login` y `/logout`; `/` devolvía 404 y no existían pantallas de artículos, movimientos ni administración. Tampoco se implementaron atributos dinámicos (RF-004/RF-005) ni ciclo de vida de enseres (RF-008), por lo que el MVP no era funcional de extremo a extremo.
- Las pruebas PostgreSQL nunca se ejecutaron en el sprint: ESC-009 quedó omitido y la única verificación de `with_for_update` fue por inspección. `docs/arquitectura.md` y `README.md` quedaron desincronizados con el código.
- La herramienta de planificación quedó con `.agent/sprint-planner/scripts/sprint.py` como symlink roto fuera del repo; se restauró desde git antes de planificar el Sprint 002.

## Ajustes críticos
| ID | Acción | Causa que ataca | Cómo se sabrá |
|---|---|---|---|
| A001-1 | Definir un comando de pruebas único y estable y ejecutar la suite sobre PostgreSQL real (incluido ESC-009) en cada integración y cierre. | Plugin global roto y falta de PostgreSQL en la verificación; permitió omitir la prueba de concurrencia. | `python3 -m pytest -q` sale 0 sin variables especiales y `bash scripts/test-postgres.sh` sale 0 con 0 skipped y ESC-009 ejecutado. |
| A001-2 | Automatizar el esquema con migraciones (Flask-Migrate/Alembic) y el bootstrap del admin en el arranque Docker, verificado sobre volumen vacío. | `docker compose up` no dejaba la app usable sin `create_all` y alta manual del admin; ESC-011 incumplido. | Sobre volumen `pgdata` vacío, `docker compose up --build -d` aplica migraciones, permite login API/web con el admin de bootstrap y responde `/health` 200; un segundo arranque no duplica datos. |
| A001-3 | Completar en el Sprint 002 la web operativa y de administración, los atributos dinámicos, el ciclo de vida de enseres y registrar la verificación final con un agente distinto. | El Sprint 001 entregó solo APIs parciales, sin flujo usable ni verificación formal de cierre. | Existen pruebas E2E de ESC-001 a ESC-010 (web + API), todos los Must del MVP funcionan de extremo a extremo y la verificación final queda registrada con veredicto CUMPLIDO. |

## Ajustes deseables
| ID | Acción | Causa que ataca | Cómo se sabrá |
|---|---|---|---|
| A001-4 | Sincronizar `docs/arquitectura.md`, `README.md` y documentación de seguridad dentro del sprint, antes del cierre. | Documentación desactualizada respecto al código y al despliegue real. | El diff de cierre incluye los tres documentos sin marcadores "propuesto/pendiente" obsoletos y el DOD de documentación se marca con evidencia. |
| A001-5 | Exigir en cada ticket el comando de verificación exacto y evidencia por CA en el reporte; ejecutar `sprint.py revisar` antes de cerrar. | Variantes de comandos y reintentos por reportes sin evidencia (T7, T8). | Cero reintentos por evidencia faltante en el Sprint 002 y `sprint.py revisar` sin errores del sprint nuevo. |
| A001-6 | Añadir pruebas de contrato de campos editables y de permisos por rol en cada endpoint nuevo o modificado. | D-001 (PATCH permitía `status`/`category_id`) escapó a las pruebas de aceptación. | Cada endpoint del Sprint 002 tiene prueba de campos permitidos/rechazados y de 401/403; no aparecen defectos de contrato en las pruebas de sprint. |

## Optimizaciones
| ID | Acción | Causa que ataca | Cómo se sabrá |
|---|---|---|---|
| A001-7 | Incluir un script de un solo comando para levantar PostgreSQL efímero y ejecutar la suite completa. | Configuración manual de `TEST_DATABASE_URL` y prueba PostgreSQL omitida. | `bash scripts/test-postgres.sh` levanta, prueba y limpia sin pasos manuales; tiempo total registrado en la bitácora. |
| A001-8 | Centralizar la configuración de pytest en `pyproject.toml`/`pytest.ini` y usar un único comando en todos los tickets. | Cuatro variantes de comando y fallo de recolección por plugin externo. | Ningún ticket del Sprint 002 usa comandos ad-hoc distintos de `python3 -m pytest -q`. |
| A001-9 | Mantener actualizado el mapa del sprint (`sprint.py mapa`) tras cada integración y no cerrar sin `sprint.py revisar` y postmortem. | Cierre incompleto del Sprint 001 (DOD sin verificar, postmortem ausente, error de formato DOD). | Al cierre del Sprint 002 existen `postmortem-sprint002.md`, `revisar` sin errores del sprint y `sprints.md` actualizado. |
