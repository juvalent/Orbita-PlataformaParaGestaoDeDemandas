from flask import jsonify, request
from flask_jwt_extended import get_jwt

from app.schemas.auditoria_schema import AuditoriaFiltroSchema
from app.services import auditoria_service


def _perfis_do_token():
    return get_jwt().get("perfis", [])


def listar():
    filtros = AuditoriaFiltroSchema().load(request.args)
    page = filtros.pop("page")
    page_size = filtros.pop("page_size")
    return jsonify(auditoria_service.listar(filtros, page, page_size, _perfis_do_token())), 200


def obter(id_auditoria):
    return jsonify(auditoria_service.obter(id_auditoria, _perfis_do_token())), 200
