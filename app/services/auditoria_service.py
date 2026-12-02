from math import ceil

from app.errors import NaoEncontradoError, ProibidoError
from app.models import Auditoria
from app.repositories import auditoria_repository

_PERFIS_ANALISTA = {"analista/hub", "analista", "hub", "administrador", "admin"}


def _e_analista(perfis):
    nomes = {str(perfil).strip().casefold() for perfil in (perfis or [])}
    return bool(nomes & _PERFIS_ANALISTA)


def _exigir_analista(perfis):
    if not _e_analista(perfis):
        raise ProibidoError("Apenas o Analista/Hub pode consultar os registros de auditoria.")


def _serializar(auditoria, nome_usuario=None, email_usuario=None):
    return {
        "id_auditoria": auditoria.id_auditoria,
        "id_usuario": auditoria.id_usuario,
        "usuario": nome_usuario,
        "usuario_email": email_usuario,
        "entidade": auditoria.entidade,
        "modulo": auditoria.entidade,
        "id_registro": auditoria.id_registro,
        "acao": auditoria.acao,
        "detalhes": auditoria.detalhes,
        "descricao": auditoria.detalhes,
        "data_hora": auditoria.data_hora.isoformat() if auditoria.data_hora else None,
    }


def registrar(id_usuario, entidade, id_registro, acao, detalhes=None):
    if id_usuario is None:
        return None
    return auditoria_repository.adicionar(Auditoria(
        id_usuario=id_usuario,
        entidade=entidade,
        id_registro=id_registro,
        acao=acao,
        detalhes=detalhes,
    ))


def listar(filtros, page, page_size, perfis):
    _exigir_analista(perfis)
    linhas, total = auditoria_repository.listar(filtros, page, page_size)
    return {
        "items": [_serializar(auditoria, nome, email) for auditoria, nome, email in linhas],
        "page": page,
        "page_size": page_size,
        "total": total,
        "pages": ceil(total / page_size) if total else 0,
    }


def obter(id_auditoria, perfis):
    _exigir_analista(perfis)
    linha = auditoria_repository.buscar_por_id(id_auditoria)
    if linha is None:
        raise NaoEncontradoError("Registro de auditoria não encontrado.")
    return _serializar(*linha)
