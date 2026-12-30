from flask import Blueprint

from .auth import bp as auth_bp
from .views import bp as views_bp
from .items import bp as items_bp
from .movements import bp as movements_bp

web_bp = Blueprint("web", __name__)
web_bp.register_blueprint(auth_bp)
web_bp.register_blueprint(views_bp)
web_bp.register_blueprint(items_bp)
web_bp.register_blueprint(movements_bp)
