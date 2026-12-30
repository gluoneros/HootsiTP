# Seguridad

| ID | Severidad | Título | Dónde | Estado |
|--|--|--|--|--|
| SEC-001 | Alta | Dependencias con vulnerabilidades conocidas | requirements.txt | Corregido |

### SEC-001: Dependencias con vulnerabilidades conocidas
- Origen: control
- Atacante e impacto: un atacante remoto podría aprovechar vulnerabilidades conocidas de Flask/Jinja2 si se exponen las vistas o plantillas afectadas.
- Evidencia: `pip-audit -r requirements.txt --no-deps --disable-pip` reporta Flask 3.0.3 (PYSEC-2026-2151), Jinja2 3.1.4 (PYSEC-2026-1475, PYSEC-2026-1472, PYSEC-2026-1471), python-dotenv 1.0.1 (PYSEC-2026-2270), Werkzeug 3.1.8 (PYSEC-2026-4312) y pytest 8.2.2 (PYSEC-2026-1845).
- Mejora: actualizar Flask a 3.1.3, Jinja2 a 3.1.6, python-dotenv a 1.2.2, Werkzeug a 3.1.9, pytest a 9.0.3 y dependencias compatibles (blinker 1.9.0).
- Comprobación: `pip-audit -r requirements.txt --no-deps --disable-pip`

## Repetición 2026-12-29 · commit d49fca9
- SEC-001: `pip-audit -r requirements.txt --no-deps --disable-pip` → exit 0 → Corregido
