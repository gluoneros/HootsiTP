import importlib
import importlib.util

from flask import Blueprint

def register_api(app):
    api_bp = Blueprint("api", __name__)
    api_bp.register_blueprint(importlib.import_module(".auth", __name__).bp)
    for module_name in ("users", "locations", "categories", "items", "movements"):
        module_path = f"{__name__}.{module_name}"
        if importlib.util.find_spec(module_path) is not None:
            module = importlib.import_module(f".{module_name}", __name__)
            api_bp.register_blueprint(module.bp)
    app.register_blueprint(api_bp, url_prefix="/api/v1")
