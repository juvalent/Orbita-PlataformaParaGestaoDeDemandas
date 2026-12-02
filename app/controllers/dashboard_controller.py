from flask import jsonify
from flask_jwt_extended import get_jwt, get_jwt_identity

from app.services import dashboard_service


def resumo():
    return jsonify(dashboard_service.resumo(
        int(get_jwt_identity()), get_jwt().get("perfis", []))), 200
