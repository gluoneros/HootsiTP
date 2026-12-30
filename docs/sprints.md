# Sprints
Activo: 002

| Sprint | Fechas | Objetivo | SP plan | SP hechos | Estado |
|---|---|---|---|---|---|
| 001 | 2026-12-29 → 2027-01-12 | Fundación Flask + PostgreSQL, limpieza legacy, auth/RBAC, catálogos base y flujo vertical de mercancía (API REST + pruebas) | 29 | 29 | Completado |
| 002 | 2026-12-30 → 2027-01-13 | MVP funcional completo: arranque reproducible con migraciones/bootstrap, atributos dinámicos, ciclo de vida de enseres, web completa (dashboard, artículos, movimientos y administración), pruebas PostgreSQL reales, verificación responsiva y carga RNF-001 | 56 | 56 | Completado |

## Sin planificar
| Requisito o historia | Razón |
|---|---|
| RF-014 (etiquetas QR y exportación CSV) | Prioridad `Won't`; fuera del alcance del MVP según `docs/spec.md`. |
| Seguridad: revisar y purgar `.env` histórico en git (`64444bb`/`53cb778`) | Requiere confirmación del usuario sobre si el `SECRET_KEY` era real (`docs/spec.md` §10). |
| OBJ-4 (prueba manual guiada con 3 operadores reales en <= 60 segundos) | Requiere sesión con 3 operadores humanos y piloto posterior al despliegue del MVP; se agenda tras cerrar el Sprint 002. |
