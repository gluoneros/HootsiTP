# Controles de seguridad

## 2026-12-29 21:28 · commit d49fca9
| Control | Estado | Detalle (sin valores) |
|--|--|--|
| archivos sensibles versionados | OK | - |
| posibles secretos actuales | HALLAZGOS | templates/login.html:25, tests/test_api_categories.py:24, tests/test_api_items.py:12, tests/test_api_items.py:27, tests/test_api_locations.py:24, tests/test_api_movements.py:16, tests/test_api_movements.py:30, tests/test_api_users.py:21, tests/test_api_users.py:31, tests/test_api_users.py:39, tests/test_api_users.py:51, tests/test_api_users.py:71, tests/test_api_users.py:72, tests/test_api_users.py:75, tests/test_api_users.py:76, tests/test_sprint001_tester.py:38, tests/test_sprint001_tester.py:234, tests/test_sprint001_tester.py:235, tests/test_sprint001_tester.py:245, tests/test_sprint001_tester.py:328 |
| posibles secretos en el historial | HALLAZGOS | 0cf5c09 tests/test_api_items.py, 0cf5c09 tests/test_api_movements.py, 536c128 tests/test_sprint001_tester.py, 64444bb innovacionEduca/AdminLTE-3.2.0/iframe-dark.html, 64444bb innovacionEduca/AdminLTE-3.2.0/iframe.html, 64444bb innovacionEduca/AdminLTE-3.2.0/index.html, 64444bb innovacionEduca/AdminLTE-3.2.0/index2.html, 64444bb innovacionEduca/AdminLTE-3.2.0/index3.html, 64444bb innovacionEduca/AdminLTE-3.2.0/pages/UI/buttons.html, 64444bb innovacionEduca/AdminLTE-3.2.0/pages/UI/general.html, 64444bb innovacionEduca/AdminLTE-3.2.0/pages/UI/icons.html, 64444bb innovacionEduca/AdminLTE-3.2.0/pages/UI/modals.html, 64444bb innovacionEduca/AdminLTE-3.2.0/pages/UI/navbar.html, 64444bb innovacionEduca/AdminLTE-3.2.0/pages/UI/ribbons.html, 64444bb innovacionEduca/AdminLTE-3.2.0/pages/UI/sliders.html, 64444bb innovacionEduca/AdminLTE-3.2.0/pages/UI/timeline.html, 64444bb innovacionEduca/AdminLTE-3.2.0/pages/calendar.html, 64444bb innovacionEduca/AdminLTE-3.2.0/pages/charts/chartjs.html, 64444bb innovacionEduca/AdminLTE-3.2.0/pages/charts/flot.html, 64444bb innovacionEduca/AdminLTE-3.2.0/pages/charts/inline.html |
| requirements.txt | NO EJECUTADO | la herramienta falló: ModuleNotFoundError: No module named 'msgpack' |

## 2026-12-29 21:29 · commit d49fca9
| Control | Estado | Detalle (sin valores) |
|--|--|--|
| archivos sensibles versionados | OK | - |
| posibles secretos actuales | HALLAZGOS | templates/login.html:25, tests/test_api_categories.py:24, tests/test_api_items.py:12, tests/test_api_items.py:27, tests/test_api_locations.py:24, tests/test_api_movements.py:16, tests/test_api_movements.py:30, tests/test_api_users.py:21, tests/test_api_users.py:31, tests/test_api_users.py:39, tests/test_api_users.py:51, tests/test_api_users.py:71, tests/test_api_users.py:72, tests/test_api_users.py:75, tests/test_api_users.py:76, tests/test_sprint001_tester.py:38, tests/test_sprint001_tester.py:234, tests/test_sprint001_tester.py:235, tests/test_sprint001_tester.py:245, tests/test_sprint001_tester.py:328 |
| posibles secretos en el historial | HALLAZGOS | 0cf5c09 tests/test_api_items.py, 0cf5c09 tests/test_api_movements.py, 536c128 tests/test_sprint001_tester.py, 64444bb innovacionEduca/AdminLTE-3.2.0/iframe-dark.html, 64444bb innovacionEduca/AdminLTE-3.2.0/iframe.html, 64444bb innovacionEduca/AdminLTE-3.2.0/index.html, 64444bb innovacionEduca/AdminLTE-3.2.0/index2.html, 64444bb innovacionEduca/AdminLTE-3.2.0/index3.html, 64444bb innovacionEduca/AdminLTE-3.2.0/pages/UI/buttons.html, 64444bb innovacionEduca/AdminLTE-3.2.0/pages/UI/general.html, 64444bb innovacionEduca/AdminLTE-3.2.0/pages/UI/icons.html, 64444bb innovacionEduca/AdminLTE-3.2.0/pages/UI/modals.html, 64444bb innovacionEduca/AdminLTE-3.2.0/pages/UI/navbar.html, 64444bb innovacionEduca/AdminLTE-3.2.0/pages/UI/ribbons.html, 64444bb innovacionEduca/AdminLTE-3.2.0/pages/UI/sliders.html, 64444bb innovacionEduca/AdminLTE-3.2.0/pages/UI/timeline.html, 64444bb innovacionEduca/AdminLTE-3.2.0/pages/calendar.html, 64444bb innovacionEduca/AdminLTE-3.2.0/pages/charts/chartjs.html, 64444bb innovacionEduca/AdminLTE-3.2.0/pages/charts/flot.html, 64444bb innovacionEduca/AdminLTE-3.2.0/pages/charts/inline.html |
| requirements.txt | HALLAZGOS | Name          Version ID              Fix Versions / ------------- ------- --------------- ------------ / flask         3.0.3   PYSEC-2026-2151 3.1.3 / flask         3.0.3   PYSEC-2026-2151 3.1.3 / jinja2        3.1.4   PYSEC-2026-1475 3.1.5 / jinja2        3.1.4   PYSEC-2026-1472 3.1.5 / jinja2        3.1.4   PYSEC-2026-1471 3.1.6 / jinja2        3.1.4   PYSEC-2026-1471 3.1.6 |

## 2026-12-29 21:38 · commit d49fca9
| Control | Estado | Detalle (sin valores) |
|--|--|--|
| archivos sensibles versionados | OK | - |
| posibles secretos actuales | OK | - |
| posibles secretos en el historial | OK | - |
| requirements.txt | OK | sin avisos conocidos |

## 2026-12-29 22:02 · commit 461f28b
| Control | Estado | Detalle (sin valores) |
|--|--|--|
| archivos sensibles versionados | OK | - |
| posibles secretos actuales | OK | - |
| posibles secretos en el historial | OK | - |
| requirements.txt | OK | sin avisos conocidos |

## 2026-12-30 00:21 · commit 6940dd8
| Control | Estado | Detalle (sin valores) |
|--|--|--|
| archivos sensibles versionados | OK | - |
| posibles secretos actuales | HALLAZGOS | templates/login.html:26, tests/test_api_category_fields.py:19, tests/test_enser_lifecycle.py:12, tests/test_enser_lifecycle.py:35, tests/test_migrations_bootstrap.py:118, tests/test_migrations_bootstrap.py:125, tests/test_web_dashboard.py:17, tests/test_web_dashboard.py:39, tests/test_web_items.py:8, tests/test_web_movements.py:11 |
| posibles secretos en el historial | HALLAZGOS | 04cb52f templates/admin/users.html, 04cb52f tests/test_web_admin_locations_users.py, 200e8e9 tests/test_web_admin_categories.py, 37ac1f6 tests/test_api_category_fields.py, 37ac1f6 tests/test_enser_lifecycle.py, 6940dd8 tests/test_web_dashboard.py, 6940dd8 tests/test_web_items.py, 6940dd8 tests/test_web_movements.py, e147ac0 scripts/load_test_items.py, fff7efa tests/test_migrations_bootstrap.py |
| requirements.txt | NO EJECUTADO | falta permiso de red (--red) |

## 2026-12-30 00:45 · commit 015ddab
| Control | Estado | Detalle (sin valores) |
|--|--|--|
| archivos sensibles versionados | OK | - |
| posibles secretos actuales | HALLAZGOS | scripts/load_test_items.py:40, scripts/load_test_items.py:184, templates/admin/users.html:13, tests/test_mvp_e2e.py:12, tests/test_mvp_e2e.py:20, tests/test_mvp_e2e.py:29, tests/test_mvp_e2e.py:45, tests/test_web_admin_categories.py:20, tests/test_web_admin_locations_users.py:21, tests/test_web_admin_locations_users.py:33, tests/test_web_admin_locations_users.py:48, tests/test_web_admin_locations_users.py:112, tests/test_web_admin_locations_users.py:113, tests/test_web_admin_locations_users.py:115, tests/test_web_admin_locations_users.py:116, tests/test_web_admin_locations_users.py:123, tests/test_web_admin_locations_users.py:130, tests/test_web_admin_locations_users.py:139, tests/test_web_admin_locations_users.py:146, tests/test_web_admin_locations_users.py:185 |
| posibles secretos en el historial | HALLAZGOS | 1e0cf1e scripts/load_test_items.py, 1e0cf1e templates/admin/users.html, 1e0cf1e tests/test_mvp_e2e.py, 1e0cf1e tests/test_web_admin_categories.py, 1e0cf1e tests/test_web_admin_locations_users.py, 37ac1f6 tests/test_api_category_fields.py, 37ac1f6 tests/test_enser_lifecycle.py, 6940dd8 tests/test_web_dashboard.py, 6940dd8 tests/test_web_items.py, 6940dd8 tests/test_web_movements.py, fff7efa tests/test_migrations_bootstrap.py |
| requirements.txt | OK | sin avisos conocidos |

## 2026-12-30 00:46 · commit 015ddab
| Control | Estado | Detalle (sin valores) |
|--|--|--|
| archivos sensibles versionados | OK | - |
| posibles secretos actuales | HALLAZGOS | tests/test_web_admin_locations_users.py:199 |
| posibles secretos en el historial | OK | - |
| requirements.txt | OK | sin avisos conocidos |

## 2026-12-30 00:46 · commit 015ddab
| Control | Estado | Detalle (sin valores) |
|--|--|--|
| archivos sensibles versionados | OK | - |
| posibles secretos actuales | OK | - |
| posibles secretos en el historial | OK | - |
| requirements.txt | OK | sin avisos conocidos |

## 2026-12-30 00:47 · commit 015ddab
| Control | Estado | Detalle (sin valores) |
|--|--|--|
| archivos sensibles versionados | OK | - |
| posibles secretos actuales | OK | - |
| posibles secretos en el historial | OK | - |
| requirements.txt | OK | sin avisos conocidos |

## 2026-12-30 12:37 · commit e784ea9
| Control | Estado | Detalle (sin valores) |
|--|--|--|
| archivos sensibles versionados | OK | - |
| posibles secretos actuales | OK | - |
| posibles secretos en el historial | OK | - |
| requirements.txt | NO EJECUTADO | falta permiso de red (--red) |

## 2026-12-30 12:39 · commit e784ea9
| Control | Estado | Detalle (sin valores) |
|--|--|--|
| archivos sensibles versionados | OK | - |
| posibles secretos actuales | OK | - |
| posibles secretos en el historial | OK | - |
| requirements.txt | OK | sin avisos conocidos |
