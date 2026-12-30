# Postmortem — Sprint 002

Fecha: 2026-12-30 · Estado: cerrado con limitaciones (verificación independiente NO CUMPLIDO)

## Resultado
| Métrica | Valor |
|---|---|
| Tickets terminados | 13/13 |
| SP terminados / planificados | 56/56 |
| Grupos cerrados | S002-G1, S002-G2, S002-G3, S002-G4 |
| Suite SQLite integrada | 297 passed, 2 skipped (los skips requieren PostgreSQL) |
| Suite PostgreSQL real | 297 passed, 0 skipped |
| Carga RNF-001 | 50.000 artículos, 50 usuarios, p95 108.3 ms |
| Verificación visual | Pendiente de navegador operativo |

## Entregado
- Arranque reproducible con Flask-Migrate/Alembic, entrypoint Docker y bootstrap idempotente del administrador.
- API de categorías/campos dinámicos, validación de atributos, ciclo de vida e historial de enseres.
- Web responsiva server-side para dashboard, artículos, movimientos y administración.
- Suite E2E de escenarios MVP, guardas responsivas estáticas e índices de búsqueda PostgreSQL.
- Script reproducible de carga y resultados documentados.

## Lo que funcionó
- La división por grupos y el aislamiento de archivos permitió ejecutar codex y pi en paralelo sin conflictos de implementación.
- Los servicios compartidos mantuvieron las mismas reglas entre API y web.
- La ejecución PostgreSQL real confirmó migraciones, concurrencia y ESC-009 sin skips.

## Deuda y limitaciones
- Falta una revisión visual manual con navegador a 360px y 1280px; las guardas estáticas sí pasan.
- Los formularios web no incluyen CSRF, fuera del alcance de la spec del MVP.
- El historial antiguo de `.env` requiere confirmación del usuario y permanece fuera de alcance.

## Acciones posteriores
1. Ejecutar revisión visual manual cuando el navegador esté disponible.
2. Valorar protección CSRF antes de exposición pública.
3. Definir estrategia de backups y retención PostgreSQL.
