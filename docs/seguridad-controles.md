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
