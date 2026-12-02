import os
from datetime import timedelta

from dotenv import load_dotenv
from flask import Flask
from flask_cors import CORS

from app.extensions import db, jwt, limiter
from app.middlewares.error_handler import registrar_error_handlers

load_dotenv()


def create_app(config=None):
    app = Flask(__name__)
    app.json.ensure_ascii = False

    db_url = os.getenv("DATABASE_URL")
    if db_url and db_url.startswith("postgres://"):
        db_url = db_url.replace("postgres://", "postgresql://", 1)

    app.config["SQLALCHEMY_DATABASE_URI"] = db_url
    app.config["JWT_SECRET_KEY"] = os.getenv("JWT_SECRET_KEY")
    app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(hours=2)

    if config:
        app.config.update(config)

    if not app.config["SQLALCHEMY_DATABASE_URI"]:
        raise RuntimeError("Defina DATABASE_URL no arquivo .env")
    if not app.config["JWT_SECRET_KEY"]:
        raise RuntimeError("Defina JWT_SECRET_KEY no arquivo .env")

    CORS(app)
    db.init_app(app)
    jwt.init_app(app)
    limiter.init_app(app)

    from app import models

    registrar_error_handlers(app)

    from app.routes import (bp_auditoria, bp_auth, bp_dashboard, bp_desafio,
                            bp_health, bp_ia, bp_ideia, bp_match, bp_mvp,
                            bp_projeto, bp_resultado, bp_triagem)
    app.register_blueprint(bp_health)
    app.register_blueprint(bp_auth)
    app.register_blueprint(bp_ideia)
    app.register_blueprint(bp_desafio)
    app.register_blueprint(bp_match)
    app.register_blueprint(bp_triagem)
    app.register_blueprint(bp_ia)
    app.register_blueprint(bp_projeto)
    app.register_blueprint(bp_mvp)
    app.register_blueprint(bp_resultado)
    app.register_blueprint(bp_auditoria)
    app.register_blueprint(bp_dashboard)

    return app
