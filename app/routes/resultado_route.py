from flask import Blueprint, request
from flask_jwt_extended import verify_jwt_in_request

from app.controllers import resultado_controller

bp_resultado = Blueprint("resultado", __name__, url_prefix="/api/v1/resultados")


@bp_resultado.before_request
def exigir_token():
    if request.method == "OPTIONS":
        return None
    verify_jwt_in_request()


bp_resultado.add_url_rule("", view_func=resultado_controller.criar, methods=["POST"])
bp_resultado.add_url_rule("", view_func=resultado_controller.listar, methods=["GET"])
bp_resultado.add_url_rule("/<int:id_resultado>", view_func=resultado_controller.obter, methods=["GET"])
bp_resultado.add_url_rule("/<int:id_resultado>", view_func=resultado_controller.atualizar, methods=["PATCH", "PUT"])
bp_resultado.add_url_rule("/<int:id_resultado>/evidencias", view_func=resultado_controller.registrar_evidencia, methods=["POST"])
bp_resultado.add_url_rule("/<int:id_resultado>/evidencias", view_func=resultado_controller.listar_evidencias, methods=["GET"])
