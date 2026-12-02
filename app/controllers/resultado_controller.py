from flask import jsonify, request
from flask_jwt_extended import get_jwt, get_jwt_identity

from app.schemas.resultado_schema import (EvidenciaResultadoCriarSchema,
                                          ResultadoAtualizarSchema,
                                          ResultadoCriarSchema,
                                          ResultadoFiltroSchema)
from app.services import resultado_service


def _json_da_requisicao():
    return request.get_json(silent=True) or {}


def _id_usuario_logado():
    return int(get_jwt_identity())


def _perfis_do_token():
    return get_jwt().get("perfis", [])


def criar():
    dados = ResultadoCriarSchema().load(_json_da_requisicao())
    return jsonify(resultado_service.criar(
        dados, _id_usuario_logado(), _perfis_do_token())), 201


def listar():
    filtros = ResultadoFiltroSchema().load(request.args)
    page = filtros.pop("page")
    page_size = filtros.pop("page_size")
    return jsonify(resultado_service.listar(
        filtros, page, page_size, _id_usuario_logado(), _perfis_do_token())), 200


def obter(id_resultado):
    return jsonify(resultado_service.obter(
        id_resultado, _id_usuario_logado(), _perfis_do_token())), 200


def atualizar(id_resultado):
    dados = ResultadoAtualizarSchema().load(_json_da_requisicao())
    return jsonify(resultado_service.atualizar(
        id_resultado, dados, _id_usuario_logado(), _perfis_do_token())), 200


def registrar_evidencia(id_resultado):
    dados = EvidenciaResultadoCriarSchema().load(_json_da_requisicao())
    return jsonify(resultado_service.registrar_evidencia(
        id_resultado, dados, _id_usuario_logado(), _perfis_do_token())), 201


def listar_evidencias(id_resultado):
    return jsonify(resultado_service.listar_evidencias(
        id_resultado, _id_usuario_logado(), _perfis_do_token())), 200
