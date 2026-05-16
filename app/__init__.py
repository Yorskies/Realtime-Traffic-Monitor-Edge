import os
from flask import Flask
from config import CONFIG


def create_app():
    # Tentukan lokasi template & static relatif terhadap root project
    base_dir = os.path.dirname(os.path.dirname(__file__))
    templates_dir = os.path.join(base_dir, "templates")
    static_dir = os.path.join(base_dir, "static")

    app = Flask(
        __name__,
        template_folder=templates_dir,
        static_folder=static_dir,
    )
    app.config["APP_CONFIG"] = CONFIG

    # API JSON (prefix /api)
    from .api import api_bp
    app.register_blueprint(api_bp, url_prefix="/api")

    # Views HTML (dashboard)
    from .views import views_bp
    app.register_blueprint(views_bp)

    return app
