from flask import jsonify, request
from flask_jwt_extended import get_jwt, get_jwt_identity

from app.schemas.mvp_schema import (EvidenciaMvpCriarSchema, MvpAtualizarSchema,
                                    MvpCriarSchema, MvpFiltroSchema)
from app.services import mvp_service


def _json_da_requisicao():
    return request.get_json(silent=True) or {}


def _id_usuario_logado():
    return int(get_jwt_identity())


def _perfis_do_token():
    return get_jwt().get("perfis", [])


def criar():
    dados = MvpCriarSchema().load(_json_da_requisicao())
    return jsonify(mvp_service.criar(dados, _id_usuario_logado(), _perfis_do_token())), 201


def listar():
    filtros = MvpFiltroSchema().load(request.args)
    page = filtros.pop("page")
    page_size = filtros.pop("page_size")
    return jsonify(mvp_service.listar(
        filtros, page, page_size, _id_usuario_logado(), _perfis_do_token())), 200


def obter(id_mvp):
    return jsonify(mvp_service.obter(id_mvp, _id_usuario_logado(), _perfis_do_token())), 200


def atualizar(id_mvp):
    dados = MvpAtualizarSchema().load(_json_da_requisicao())
    return jsonify(mvp_service.atualizar(
        id_mvp, dados, _id_usuario_logado(), _perfis_do_token())), 200


def registrar_evidencia(id_mvp):
    dados = EvidenciaMvpCriarSchema().load(_json_da_requisicao())
    return jsonify(mvp_service.registrar_evidencia(
        id_mvp, dados, _id_usuario_logado(), _perfis_do_token())), 201


def listar_evidencias(id_mvp):
    return jsonify(mvp_service.listar_evidencias(
        id_mvp, _id_usuario_logado(), _perfis_do_token())), 200
