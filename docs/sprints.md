# Sprints
Activo: 001

| Sprint | Fechas | Objetivo | SP plan | SP hechos | Estado |
|---|---|---|---|---|---|
| 001 | 2026-12-29 → 2027-01-12 | Fundación Flask + PostgreSQL, limpieza legacy, auth/RBAC, catálogos base y flujo vertical de mercancía (API REST + pruebas) | 29 | 29 | Completado |

## Sin planificar
| Requisito o historia | Razón |
|---|---|
| RF-004 (gestión y validación de atributos dinámicos por categoría) | Se planifica en Sprint 002 sobre el modelo `CategoryField` y columna `attributes` ya creados en `S001-T1`. |
| RF-005 (desactivación de atributo dinámico conservando valores previos) | Depende de `RF-004` (Sprint 002). |
| RF-008 (ciclo de vida y reasignación de enseres con historial) | Se planifica en Sprint 002 reutilizando el módulo `movements` de `S001-T9`. |
| RF-011 (resumen/dashboard web por categoría, estado y ubicación) | Prioridad `Should`; se planifica junto con las pantallas web completas en Sprint 002/003. |
| RF-014 (etiquetas QR y exportación CSV) | Prioridad `Won't`; fuera del alcance del MVP según `docs/spec.md`. |
| RNF-001 (prueba de carga: p95 < 500 ms con 50.000 artículos y 50 usuarios) | Requiere dataset sintetizado y PostgreSQL levantado; se planifica tras completar `RF-004` y `RF-008`. |
| RNF-006 (maquetación responsiva 360px/1280px de vistas web CRUD/movimientos) | Solo `/login` entra en Sprint 001 (`S001-T4`); las pantallas `/items`, `/admin/*` y `/` van en Sprint 002/003. |
| Seguridad: revisar y purgar `.env` histórico en git (`64444bb`/`53cb778`) | Requiere confirmación del usuario sobre si el `SECRET_KEY` era real (`docs/spec.md` §10). |
| Deuda técnica: `hootsip.dockerfile` y `pyproject.toml` (`requires-python = ">=3.14"`, `dependencies = []`) | No bloquean el flujo vertical; se resuelven al consolidar despliegue/empaquetado en Sprint 002. |
