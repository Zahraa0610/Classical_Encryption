"""Run with:  cd backend && flask --app app run --debug   (serves on port 5000)"""
from flask import Flask

from core.api import api
from core.registry import load_blueprints


def create_app() -> Flask:
    app = Flask(__name__)
    app.register_blueprint(api)
    for bp in load_blueprints():
        app.register_blueprint(bp)
    return app


app = create_app()
