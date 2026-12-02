from flask import Blueprint, request
from flask_jwt_extended import verify_jwt_in_request

from app.controllers import auditoria_controller

bp_auditoria = Blueprint("auditoria", __name__, url_prefix="/api/v1/auditoria")


@bp_auditoria.before_request
def exigir_token():
    if request.method == "OPTIONS":
        return None
    verify_jwt_in_request()


bp_auditoria.add_url_rule("", view_func=auditoria_controller.listar, methods=["GET"])
bp_auditoria.add_url_rule("/<int:id_auditoria>", view_func=auditoria_controller.obter, methods=["GET"])
