# Diagnóstico: HootsiTP (2026-02-19)

**Resumen:** Sistema CRUD de inventario con Flask + MySQL + SQLAlchemy (~164 líneas de código). Funciona a nivel de código de aplicación, pero sin pruebas, sin documentación técnica y con problemas de configuración y seguridad.
**Siguiente agente:** **seguridad**, porque hay un `.env` con `SECRET_KEY` versionado en el historial git (regla 1). Alternativa: **documentación** si se prefiere ignorar el secreto.

| Fase | Estado | Evidencia | Qué falta |
|---|---|---|---|
| Ideación | Parcial | `README.md` describe "inventory system, CRUD, Flask + MySQL"; no dice problema ni para quién | Declaración breve de propósito y usuarios |
| Documentación | Falta | scan: 0 docs de arquitectura/alcance; solo README de instalación | Alcance y arquitectura escritos desde el código |
| Planeación | Falta | scan: 0 documentos de plan; sin backlog ni tareas | Lista de tareas con criterio de terminado |
| Desarrollo | Parcial | `app.py` implementa listar/crear/editar/borrar; `requirements.txt` completo | Duplicación `Inventory` en `app.py` y `models/inventorys.py` (con `db` distintos); `index.py` usa `utils.db` no ligado a la app; `hootsip.dockerfile` copia solo `app.py` |
| Tests | Falta | 0 archivos de prueba (scan), 0 CI; no ejecutadas | Pruebas del CRUD + ejecución en verde |
| Seguridad | Falta | `.env` con `SECRET_KEY` en historial (commits `64444bb`/`53cb778`); `docker-compose.yml`: `MYSQL_ROOT_PASSWORD: root`; `app.py`: `debug=True`; a favor: dependencias fijadas con `==` | Rotar/quitar secreto, sin hardcoded, sin debug en producción |
| Despliegue | Parcial | `Dockerfile` + `docker-compose.yml` existen | Incoherencias: DB `contactsdb` ≠ env del README, sin credenciales compartidas, sin volumen de datos, `links` obsoleto, sin forma de volver atrás |

## Alertas

1. **Secreto versionado**: `innovacionEduca/argon-dashboard-django-master/.env` (claves `DEBUG`, `SECRET_KEY`, `SERVER`) existe en commits históricos aunque ya fue borrado del working tree. Si los valores eran reales, trátalos como expuestos: rotar y purgar el historial (`git filter-repo`).
2. `MYSQL_ROOT_PASSWORD: root` hardcodeado en `docker-compose.yml` y puerto 3306 expuesto al host.
3. `app.run(debug=True)` en `app.py` e `index.py`.
4. Ningún archivo del proyecto contenía instrucciones dirigidas al agente (revisado).

## Lo que no pude verificar

- Que la aplicación arranque o el CRUD funcione (no ejecuté código, permiso de la skill).
- Si el `SECRET_KEY` del `.env` histórico era real o placeholder.
- Si el `.env` local actual (ignorada por git) existe y tiene valores.

## Tu percepción vs. el repo

Percepción del usuario: "a medio desarrollar". El repo: coincide — la app CRUD está escrita, pero le faltan pruebas, docs, plan y correcciones de configuración. La capa "docker" (últimos commits) quedó incoherente con el código.

---
*Generado por la skill `scout`. Solo lectura: no se modificó código del proyecto.*