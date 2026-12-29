# Resultados de pruebas

## 2026-12-29 · sprint · NO VÁLIDO
- Probador: opencode:github-copilot/claude-sonnet-4.6 · desarrolló: codex, opencode
- Suite `python3 -m pytest -p no:playwright -q`: exit 0
- Cobertura antes: 112 passed, 1 skipped, 73 warnings in 27.03s
- Cobertura después: 112 passed, 1 skipped, 82 warnings in 27.12s

| Referencia | Caso | Resultado | Evidencia | Puede fallar porque |
|--|--|--|--|--|
| S001-T1 | CA-1 | SIN PROBAR | - | - |
| S001-T1 | CA-2 | SIN PROBAR | - | - |
| S001-T1 | CA-3 | SIN PROBAR | - | - |
| S001-T1 | CA-4 | SIN PROBAR | - | - |
| S001-T1 | CA-5 | SIN PROBAR | - | - |
| S001-T2 | CA-1 | SIN PROBAR | - | - |
| S001-T2 | CA-2 | SIN PROBAR | - | - |
| S001-T2 | CA-3 | SIN PROBAR | - | - |
| S001-T2 | CA-4 | SIN PROBAR | - | - |
| S001-T3 | CA-1 | SIN PROBAR | - | - |
| S001-T3 | CA-2 | SIN PROBAR | - | - |
| S001-T3 | CA-3 | SIN PROBAR | - | - |
| S001-T3 | CA-4 | SIN PROBAR | - | - |
| S001-T4 | CA-1 | SIN PROBAR | - | - |
| S001-T4 | CA-2 | SIN PROBAR | - | - |
| S001-T4 | CA-3 | SIN PROBAR | - | - |
| S001-T4 | CA-4 | SIN PROBAR | - | - |
| S001-T4 | CA-5 | SIN PROBAR | - | - |
| S001-T5 | CA-1 | SIN PROBAR | - | - |
| S001-T5 | CA-2 | SIN PROBAR | - | - |
| S001-T5 | CA-3 | SIN PROBAR | - | - |
| S001-T5 | CA-4 | SIN PROBAR | - | - |
| S001-T6 | CA-1 | SIN PROBAR | - | - |
| S001-T6 | CA-2 | SIN PROBAR | - | - |
| S001-T6 | CA-3 | SIN PROBAR | - | - |
| S001-T7 | CA-1 | SIN PROBAR | - | - |
| S001-T7 | CA-2 | SIN PROBAR | - | - |
| S001-T7 | CA-3 | SIN PROBAR | - | - |
| S001-T8 | CA-1 | SIN PROBAR | - | - |
| S001-T8 | CA-2 | SIN PROBAR | - | - |
| S001-T8 | CA-3 | SIN PROBAR | - | - |
| S001-T8 | CA-4 | SIN PROBAR | - | - |
| S001-T9 | CA-1 | SIN PROBAR | - | - |
| S001-T9 | CA-2 | SIN PROBAR | - | - |
| S001-T9 | CA-3 | SIN PROBAR | - | - |
| S001-T9 | CA-4 | SIN PROBAR | - | - |
| S001-T9 | CA-5 | SIN PROBAR | - | - |
- Problema: sin probar: S001-T1 CA-1
- Problema: sin probar: S001-T1 CA-2
- Problema: sin probar: S001-T1 CA-3
- Problema: sin probar: S001-T1 CA-4
- Problema: sin probar: S001-T1 CA-5
- Problema: sin probar: S001-T2 CA-1
- Problema: sin probar: S001-T2 CA-2
- Problema: sin probar: S001-T2 CA-3
- Problema: sin probar: S001-T2 CA-4
- Problema: sin probar: S001-T3 CA-1
- Problema: sin probar: S001-T3 CA-2
- Problema: sin probar: S001-T3 CA-3
- Problema: sin probar: S001-T3 CA-4
- Problema: sin probar: S001-T4 CA-1
- Problema: sin probar: S001-T4 CA-2
- Problema: sin probar: S001-T4 CA-3
- Problema: sin probar: S001-T4 CA-4
- Problema: sin probar: S001-T4 CA-5
- Problema: sin probar: S001-T5 CA-1
- Problema: sin probar: S001-T5 CA-2
- Problema: sin probar: S001-T5 CA-3
- Problema: sin probar: S001-T5 CA-4
- Problema: sin probar: S001-T6 CA-1
- Problema: sin probar: S001-T6 CA-2
- Problema: sin probar: S001-T6 CA-3
- Problema: sin probar: S001-T7 CA-1
- Problema: sin probar: S001-T7 CA-2
- Problema: sin probar: S001-T7 CA-3
- Problema: sin probar: S001-T8 CA-1
- Problema: sin probar: S001-T8 CA-2
- Problema: sin probar: S001-T8 CA-3
- Problema: sin probar: S001-T8 CA-4
- Problema: sin probar: S001-T9 CA-1
- Problema: sin probar: S001-T9 CA-2
- Problema: sin probar: S001-T9 CA-3
- Problema: sin probar: S001-T9 CA-4
- Problema: sin probar: S001-T9 CA-5

## 2026-12-29 · sprint · CON DEFECTOS
- Probador: opencode:deepseek/deepseek-v4-pro · desarrolló: codex, opencode
- Suite `python3 -m pytest -p no:playwright -q`: exit 0
- Cobertura antes: 112 passed, 1 skipped, 82 warnings in 26.91s
- Cobertura después: 154 passed, 2 skipped, 1 xfailed, 104 warnings in 27.08s

| Referencia | Caso | Resultado | Evidencia | Puede fallar porque |
|--|--|--|--|--|
| S001-T1 | CA-1 | PASA | tests/test_sprint001_tester.py::test_t1_ca1_factory_health_and_single_db | rompí GET /health a {"status":"nok"} → falló; y test_t1_ca1_factory_reads_env_and_override rompiendo la lectura de SECRET_KEY del entorno a un valor hardcodeado → falló |
| S001-T1 | CA-2 | PASA | tests/test_sprint001_tester.py::test_t1_ca2_item_model_base_fields_no_mac | añadí una columna mac_address al modelo Item → la prueba falló por "mac_address" in columns |
| S001-T1 | CA-3 | PASA | tests/test_sprint001_tester.py::test_t1_ca3_api_errors_uniform_json | cambié el manejador de errores HTTP para devolver code "broken" en los 5 status (400/401/403/404/409) → fallaron |
| S001-T1 | CA-4 | PASA | tests/test_sprint001_tester.py::test_t1_ca4_no_mysql_or_hardcoded_secrets_in_package | añadí el comentario "# mysql legacy" a hootsitp/config.py → la prueba detectó el "mysql" |
| S001-T1 | CA-5 | PASA | tests/test_sprint001_tester.py::test_t1_ca5_missing_database_url_raises | quité el raise RuntimeError (lo dejé en pass) → create_app() ya no lanzó y la prueba falló |
| S001-T2 | CA-1 | PASA | tests/test_sprint001_tester.py::test_t2_ca1_docker_compose_postgres_volume_env | cambié postgres:16-alpine a postgres:15-alpine → falló |
| S001-T2 | CA-2 | PASA | tests/test_sprint001_tester.py::test_t2_ca2_dockerfile_single_stage_gunicorn | cambié python:3.12-slim a python:3.11-slim → falló |
| S001-T2 | CA-3 | PASA | tests/test_sprint001_tester.py::test_t2_ca3_requirements_dependencies | sustituí gunicorn==22.0.0 por mysqlclient==2.2.0 → falló (mysqlclient presente + gunicorn ausente) |
| S001-T2 | CA-4 | PASA | tests/test_sprint001_tester.py::test_t2_ca4_env_example_and_wsgi | borré la línea SECRET_KEY de .env.example → falló |
| S001-T3 | CA-1 | PASA | tests/test_sprint001_tester.py::test_t3_ca1_no_get_delete_routes | añadí una ruta GET /delete/<int:item_id> que devuelve 200 → falló |
| S001-T3 | CA-2 | PASA | tests/test_sprint001_tester.py::test_t3_ca2_legacy_reexports_single_db_and_no_inventory | añadí una class Inventory a models/inventorys.py → falló |
| S001-T3 | CA-3 | PASA | tests/test_sprint001_tester.py::test_t3_ca3_app_and_index_thin_wrappers | cambié debug=False por debug=True en app.py → falló |
| S001-T3 | CA-4 | PASA | tests/test_sprint001_tester.py::test_t3_ca4_routes_no_physical_delete | añadí una ruta '/delete/<int:item_id>' a routes/routes.py → falló |
| S001-T4 | CA-1 | PASA | tests/test_sprint001_tester.py::test_t4_ca1_login_valid_invalid_inactive_no_hash | hice que login incluyera password_hash en la respuesta → falló |
| S001-T4 | CA-2 | PASA | tests/test_sprint001_tester.py::test_t4_ca2_logout_requires_session_and_clears | quité @login_required del endpoint logout → logout sin sesión devolvió 200 → falló |
| S001-T4 | CA-3 | PASA | tests/test_sprint001_tester.py::test_t4_ca3_web_redirect_api_401_403 | cambié _unauthorized a devolver 200 en vez de 401 → falló |
| S001-T4 | CA-4 | PASA | tests/test_sprint001_tester.py::test_t4_ca4_blueprint_auto_registers_modules | quité "movements" del bucle de carga dinámica → faltó /api/v1/items/<id>/movements → falló |
| S001-T4 | CA-5 | PASA | tests/test_sprint001_tester.py::test_t4_ca5_login_form_and_error_message | cambié name="email" por name="mail" en templates/login.html → falló (no desborde 360px comprobado por proxy estático: viewport + ancho fluido) |
| S001-T5 | CA-1 | PASA | tests/test_sprint001_tester.py::test_t5_ca1_users_401_403_no_mutation | quité @roles_required("admin") de list_users → sin sesión devolvió 200 → falló |
| S001-T5 | CA-2 | PASA | tests/test_sprint001_tester.py::test_t5_ca2_create_user_validation_409 | cambié el mínimo de password de 8 a 4 → contraseña corta fue aceptada → falló |
| S001-T5 | CA-3 | PASA | tests/test_sprint001_tester.py::test_t5_ca3_list_users_no_hash | añadí password_hash al serializador → falló |
| S001-T5 | CA-4 | PASA | tests/test_sprint001_tester.py::test_t5_ca4_patch_user | cambié el 404 por 200 en PATCH usuario inexistente → falló |
| S001-T6 | CA-1 | PASA | tests/test_sprint001_tester.py::test_t6_ca1_list_locations_roles_filter | quité el filtro por defecto active=True (devolvió todas) → la inactiva apareció → falló |
| S001-T6 | CA-2 | PASA | tests/test_sprint001_tester.py::test_t6_ca2_create_location | cambié @roles_required("admin") por @login_required en create_location → operador creó (201) → falló |
| S001-T6 | CA-3 | PASA | tests/test_sprint001_tester.py::test_t6_ca3_patch_location | cambié el 404 por 200 en PATCH ubicación inexistente → falló |
| S001-T7 | CA-1 | PASA | tests/test_sprint001_tester.py::test_t7_ca1_list_categories_filter_fields | quité el filtro por defecto active=True → la inactiva apareció → falló |
| S001-T7 | CA-2 | PASA | tests/test_sprint001_tester.py::test_t7_ca2_create_category | cambié @roles_required("admin") por @login_required en create_category → operador creó (201) → falló |
| S001-T7 | CA-3 | PASA | tests/test_sprint001_tester.py::test_t7_ca3_patch_category | cambié el 404 por 200 en PATCH categoría inexistente → falló |
| S001-T8 | CA-1 | PASA | tests/test_sprint001_tester.py::test_t8_ca1_create_item_validation | quité la validación price<0 → price=-1 fue aceptado → falló |
| S001-T8 | CA-2 | PASA | tests/test_sprint001_tester.py::test_t8_ca2_list_items_filters_search_pagination | limité la búsqueda q a solo name → q por serial_number/manufacturer devolvió 0 → falló |
| S001-T8 | CA-3 | PASA | tests/test_sprint001_tester.py::test_t8_ca3_patch_item_no_stock_change | añadí "stock" a _EDIT_FIELDS → PATCH stock devolvió 200 → falló |
| S001-T8 | CA-4 | PASA | tests/test_sprint001_tester.py::test_t8_ca4_inactive_item_hidden_but_accessible | quité el filtro active del listado → el inactivo apareció por defecto → falló |
| S001-T9 | CA-1 | PASA | tests/test_sprint001_tester.py::test_t9_ca1_movement_validation | quité el chequeo de location en el servicio → location_id inexistente devolvió 201 en vez de 404 → falló |
| S001-T9 | CA-2 | PASA | tests/test_sprint001_tester.py::test_t9_ca2_in_then_out_and_history | dejé item.stock sin actualizar → stock no pasó a 6 → falló |
| S001-T9 | CA-3 | PASA | tests/test_sprint001_tester.py::test_t9_ca3_out_over_stock_409_no_row | desactivé el chequeo de stock insuficiente → salida excesiva devolvió 201 → falló |
| S001-T9 | CA-4 | PASA | tests/test_sprint001_tester.py::test_t9_ca4_service_uses_row_lock | quité .with_for_update() del servicio → falló; el test concurrente ESC-009 (test_t9_ca4_concurrent_withdrawals_esc009) está escrito y se salta aquí (NO-EJECUTADO) por no existir TEST_DATABASE_URL PostgreSQL; pasos: export TEST_DATABASE_URL=postgresql+psycopg2://usuario:clave@localhost/hootsitp y python3 -m pytest -p no:playwright tests/test_sprint001_tester.py -k esc009 |
| S001-T9 | CA-5 | PASA | tests/test_sprint001_tester.py::test_t9_ca5_movement_on_enser_400 | quité el chequeo de kind en api y servicio → movimiento sobre enser devolvió 201 → falló |
- D-001 → S001-BUG1: PATCH /items permite editar status y category_id fuera del contrato editable (PATCH /api/v1/items/<id> debe aceptar solo campos base + attributes + active (spec línea 78) y rechazar status/category_id con 400 sin mutar → obtenido 200 y status cambiado a "de_baja" (y category_id cambiando kind de enser a mercancia), permitiendo alterar el ciclo de vida de un enser sin historial (RF-008))
