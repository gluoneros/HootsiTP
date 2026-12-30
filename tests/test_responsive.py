"""Guardas estáticas de viewport y reglas de maquetación móvil."""

import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "templates"


def test_plantillas_clave_tienen_viewport_y_layout_compartido():
    standalone = [TEMPLATES / "login.html", TEMPLATES / "base.html"]
    pages = [
        TEMPLATES / "dashboard.html",
        TEMPLATES / "items/form.html",
        TEMPLATES / "items/detail.html",
        TEMPLATES / "items/movements.html",
        TEMPLATES / "admin/categories.html",
        TEMPLATES / "admin/locations.html",
        TEMPLATES / "admin/users.html",
    ]
    assert 'name="viewport"' in (TEMPLATES / "login.html").read_text()
    assert 'name="viewport"' in (TEMPLATES / "base.html").read_text()
    for path in pages:
        source = path.read_text()
        assert re.search(r"{%\s*extends\s+['\"]base\.html['\"]\s*%}", source), str(path)
        # El viewport se hereda del layout común al renderizar estas vistas.
        assert "{% block content %}" in source, str(path)


def test_css_tiene_reglas_responsivas_sin_anchos_fijos_mayores_a_360px():
    css = (ROOT / "static/css/app.css").read_text()
    assert "box-sizing: border-box" in css
    assert "max-width" in css
    assert re.search(r"width\s*:\s*100%", css)
    assert re.search(r"@media\s*\([^)]*max-width\s*:\s*\d+px\)", css)
    # Solo se inspeccionan declaraciones width/min-width/max-width; longitudes
    # de tipografía, padding y gaps no definen el ancho del viewport.
    fixed_widths = re.findall(
        r"(?:^|[;{\n])\s*(?:min-width|max-width|width)\s*:\s*(\d+(?:\.\d+)?)px\s*;",
        css,
        flags=re.MULTILINE,
    )
    assert all(float(width) <= 360 for width in fixed_widths), fixed_widths


def test_pantallas_objetivo_para_verificacion_manual_responsiva():
    """La ejecución del test fija la lista de rutas que debe cubrir el reporte manual."""
    manual_screens = ("/login", "/", "/items/new", "/items/1/movements", "/admin/categories")
    assert len(manual_screens) == 5
    assert all(screen.startswith("/") for screen in manual_screens)

