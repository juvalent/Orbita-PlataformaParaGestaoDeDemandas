from flask import Blueprint, request
from flask_jwt_extended import verify_jwt_in_request

from app.controllers import mvp_controller

bp_mvp = Blueprint("mvp", __name__, url_prefix="/api/v1/mvps")


@bp_mvp.before_request
def exigir_token():
    if request.method == "OPTIONS":
        return None
    verify_jwt_in_request()


bp_mvp.add_url_rule("", view_func=mvp_controller.criar, methods=["POST"])
bp_mvp.add_url_rule("", view_func=mvp_controller.listar, methods=["GET"])
bp_mvp.add_url_rule("/<int:id_mvp>", view_func=mvp_controller.obter, methods=["GET"])
bp_mvp.add_url_rule("/<int:id_mvp>", view_func=mvp_controller.atualizar, methods=["PATCH", "PUT"])
bp_mvp.add_url_rule("/<int:id_mvp>/evidencias", view_func=mvp_controller.registrar_evidencia, methods=["POST"])
bp_mvp.add_url_rule("/<int:id_mvp>/evidencias", view_func=mvp_controller.listar_evidencias, methods=["GET"])
