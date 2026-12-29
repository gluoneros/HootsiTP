from flask import Blueprint

from .auth import bp as auth_bp

web_bp = Blueprint("web", __name__)
web_bp.register_blueprint(auth_bp)
