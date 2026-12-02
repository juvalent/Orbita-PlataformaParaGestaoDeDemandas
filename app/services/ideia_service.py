"""Regras de negócio do CRUD de ideias."""

from datetime import datetime, timezone
from math import ceil

from sqlalchemy.exc import IntegrityError

from app.errors import ConflitoError, NaoEncontradoError, ProibidoError
from app.extensions import db
from app.models import Ideia
from app.repositories import (desafio_repository, ideia_repository,
                              match_repository, usuario_repository)
from app.schemas.ideia_schema import IdeiaResponseSchema
from app.services import auditoria_service

_RESPOSTA_IDEIA = IdeiaResponseSchema()
_PERFIS_ANALISTA = {"analista/hub", "analista", "hub", "administrador",
                    "admin"}
_PERFIS_GESTOR = {"gestor demandante", "gestor"}
_STATUS_EDITAVEIS = {"submetida", "rascunho", "nova", "ajustes"}
_STATUS_APROVAVEIS = {"submetida", "nova", "aceita", "em_avaliacao", "em avaliação"}
_STATUS_DECISAO_GESTOR = {"submetida", "nova", "em_avaliacao", "em avaliação", "ajustes"}
_STATUS_AJUSTES = {"submetida", "nova", "aceita", "em_avaliacao", "em avaliação"}


def _serializar(ideia, titulos=None, categorias=None):
    dados = _RESPOSTA_IDEIA.dump(ideia)
    if titulos is None:
        titulos = desafio_repository.titulos_por_ids([ideia.id_desafio])
    if categorias is None:
        categorias = desafio_repository.categorias_por_ids([ideia.id_desafio])
    dados["desafio_titulo"] = titulos.get(ideia.id_desafio)
    if not (dados.get("categoria") or "").strip() and ideia.id_desafio:
        dados["categoria"] = categorias.get(ideia.id_desafio)
    return dados


def _status_normalizado(status):
    return (status or "").strip().casefold().replace("-", "_")


def _nomes_de_perfil(perfis):
    return {str(perfil).strip().casefold() for perfil in (perfis or [])}


def _e_analista(perfis):
    return bool(_nomes_de_perfil(perfis) & _PERFIS_ANALISTA)


def _e_gestor(perfis):
    return bool(_nomes_de_perfil(perfis) & _PERFIS_GESTOR)


def _exigir_analista(perfis):
    if not _e_analista(perfis):
        raise ProibidoError("Apenas o Analista/Hub pode realizar esta ação.")


def _pode_ver(ideia, id_usuario, perfis):
    if ideia.id_autor == id_usuario or _e_analista(perfis):
        return True
    return _e_gestor(perfis) and desafio_repository.usuario_e_responsavel(
        ideia.id_desafio, id_usuario)


def _exigir_ver(ideia, id_usuario, perfis):
    if not _pode_ver(ideia, id_usuario, perfis):
        raise ProibidoError("Você não tem permissão para acessar esta ideia.")


def _escopo_de_visibilidade(id_usuario, perfis, minhas):
    if minhas:
        return {"id_autor": id_usuario}
    if _e_analista(perfis):
        return None  # vê todas
    if _e_gestor(perfis):
        return {"id_autor": id_usuario, "id_responsavel_desafio": id_usuario}
    return {"id_autor": id_usuario}


def _buscar_ideia_ou_404(id_ideia):
    ideia = ideia_repository.buscar_por_id(id_ideia)
    if ideia is None:
        raise NaoEncontradoError("Ideia não encontrada.")
    return ideia


def _validar_desafio(id_desafio):
    desafio = desafio_repository.buscar_por_id(id_desafio)
    if desafio is None:
        raise NaoEncontradoError("Desafio não encontrado.")
    return desafio


def _proximo_codigo():
    ano = datetime.now(timezone.utc).year
    ultimo_codigo = ideia_repository.ultimo_codigo_do_ano(ano)
    sequencial = 0
    if ultimo_codigo:
        try:
            sequencial = int(ultimo_codigo.rsplit("-", 1)[1])
        except (IndexError, ValueError):
            sequencial = 0
    return f"IDE-{ano}-{sequencial + 1:04d}"


def listar(filtros, page, page_size, id_usuario, perfis, minhas=False):
    filtros = {
        chave: valor.strip() if isinstance(valor, str) else valor
        for chave, valor in filtros.items()
    }
    filtros = {chave: valor for chave, valor in filtros.items() if valor not in (None, "")}
    escopo = _escopo_de_visibilidade(id_usuario, perfis, minhas)
    ideias, total = ideia_repository.listar(filtros, page, page_size, escopo)
    ids_desafio = [i.id_desafio for i in ideias if i.id_desafio]
    titulos = desafio_repository.titulos_por_ids(ids_desafio)
    categorias = desafio_repository.categorias_por_ids(ids_desafio)
    return {
        "items": [_serializar(ideia, titulos, categorias) for ideia in ideias],
        "page": page,
        "page_size": page_size,
        "total": total,
        "pages": ceil(total / page_size) if total else 0,
    }


def obter(id_ideia, id_usuario, perfis):
    ideia = _buscar_ideia_ou_404(id_ideia)
    _exigir_ver(ideia, id_usuario, perfis)
    return _serializar(ideia)


def criar(dados, id_autor, perfis=None):
    usuario = usuario_repository.buscar_por_id(id_autor)
    if usuario is None:
        raise NaoEncontradoError("Usuário autenticado não encontrado.")

    payload = dict(dados)
    payload["titulo"] = payload["titulo"].strip()
    payload["descricao"] = payload["descricao"].strip()
    for campo in ("area", "categoria", "problema_resolvido", "beneficio_esperado"):
        if isinstance(payload.get(campo), str) and not payload[campo].strip():
            payload[campo] = None

    desafio = None
    if payload.get("id_desafio") is not None:
        desafio = _validar_desafio(payload["id_desafio"])

    if not payload.get("categoria"):
        payload["categoria"] = desafio.categoria if desafio else None

    if not payload.get("area"):
        payload["area"] = usuario.area if usuario.area else None

    for tentativa in range(3):
        ideia = Ideia(
            codigo=_proximo_codigo(),
            id_autor=id_autor,
            id_desafio=payload.get("id_desafio"),
            titulo=payload["titulo"],
            descricao=payload["descricao"],
            area=payload.get("area"),
            categoria=payload.get("categoria"),
            problema_resolvido=payload.get("problema_resolvido"),
            beneficio_esperado=payload.get("beneficio_esperado"),
            status="submetida",
        )
        try:
            ideia_repository.adicionar(ideia)
            auditoria_service.registrar(
                id_autor, "ideia", ideia.id_ideia, "CRIACAO",
                f"Ideia '{ideia.titulo}' cadastrada.",
            )
            db.session.commit()
            db.session.refresh(ideia)
            return _serializar(ideia)
        except IntegrityError as erro:
            db.session.rollback()
            if tentativa == 2:
                raise ConflitoError(
                    "Não foi possível gerar um código único para a ideia. Tente novamente."
                ) from erro
    raise ConflitoError("Não foi possível cadastrar a ideia.")


def atualizar(id_ideia, dados, id_usuario, perfis):
    """Atualiza uma ideia editável, conforme autoria ou perfil de gestão."""
    ideia = _buscar_ideia_ou_404(id_ideia)

    if ideia.id_autor != id_usuario and not _e_analista(perfis):
        raise ProibidoError("Você não tem permissão para editar esta ideia.")

    status_atual = _status_normalizado(ideia.status)
    if status_atual not in _STATUS_EDITAVEIS:
        raise ProibidoError("Esta ideia não pode mais ser editada no status atual.")

    payload = dict(dados)
    for campo in ("titulo", "descricao"):
        if campo in payload:
            payload[campo] = payload[campo].strip()
    for campo in ("area", "categoria", "problema_resolvido", "beneficio_esperado"):
        if isinstance(payload.get(campo), str) and not payload[campo].strip():
            payload[campo] = None

    desafio = None
    if payload.get("id_desafio") is not None:
        desafio = _validar_desafio(payload["id_desafio"])
        if not payload.get("categoria") and not ideia.categoria and desafio.categoria:
            payload["categoria"] = desafio.categoria

    if status_atual == "ajustes":
        payload["status"] = ("em_avaliacao" if match_repository.ideia_tem_match_validado(ideia.id_ideia)
                             else "submetida")

    try:
        ideia_repository.atualizar(ideia, payload)
        auditoria_service.registrar(
            id_usuario, "ideia", ideia.id_ideia, "ATUALIZACAO",
            "Ideia atualizada: " + ", ".join(sorted(payload.keys())) + ".",
        )
        db.session.commit()
        db.session.refresh(ideia)
        return _serializar(ideia)
    except IntegrityError as erro:
        db.session.rollback()
        raise ConflitoError("Não foi possível atualizar a ideia com os dados informados.") from erro


def aprovar(id_ideia, perfis, id_usuario=None):
    _exigir_analista(perfis)
    ideia = _buscar_ideia_ou_404(id_ideia)
    status_atual = _status_normalizado(ideia.status)

    if status_atual in {"aprovada", "arquivada"}:
        raise ConflitoError("A ideia já foi aprovada ou arquivada e não pode ser aprovada novamente.")
    if status_atual not in _STATUS_APROVAVEIS:
        raise ConflitoError("A ideia não está em um status que permita aprovação.")

    return _persistir_novo_status(
        ideia, "aprovada", id_usuario, "APROVAR",
        f"Ideia '{ideia.titulo}' aprovada para conversão em projeto.",
    )


def aceitar(id_ideia, id_usuario, perfis):
    """Gestor aceita uma ideia vinculada a um de seus desafios; Analista pode aceitar qualquer uma."""
    ideia = _buscar_ideia_ou_404(id_ideia)

    if not _e_analista(perfis):
        if not _e_gestor(perfis):
            raise ProibidoError("Apenas Gestor Demandante ou Analista/Hub pode aceitar ideias.")
        if not desafio_repository.usuario_e_responsavel(ideia.id_desafio, id_usuario):
            raise ProibidoError("Você só pode aceitar ideias vinculadas aos seus desafios.")

    status_atual = _status_normalizado(ideia.status)
    if status_atual in {"aceita", "aprovada", "arquivada"}:
        raise ConflitoError("A ideia já foi aceita, aprovada ou arquivada.")
    if status_atual not in _STATUS_DECISAO_GESTOR:
        raise ConflitoError("A ideia não está em um status que permita aceitação.")

    return _persistir_novo_status(
        ideia, "aceita", id_usuario, "ACEITAR",
        f"Ideia '{ideia.titulo}' aceita.",
    )


def rejeitar(id_ideia, id_usuario, perfis):
    """Gestor rejeita uma ideia vinculada a um de seus desafios; Analista pode rejeitar qualquer uma."""
    ideia = _buscar_ideia_ou_404(id_ideia)

    if not _e_analista(perfis):
        if not _e_gestor(perfis):
            raise ProibidoError("Apenas Gestor Demandante ou Analista/Hub pode rejeitar ideias.")
        if not desafio_repository.usuario_e_responsavel(ideia.id_desafio, id_usuario):
            raise ProibidoError("Você só pode rejeitar ideias vinculadas aos seus desafios.")

    status_atual = _status_normalizado(ideia.status)
    if status_atual in {"rejeitada", "reprovada", "arquivada"}:
        raise ConflitoError("A ideia já foi rejeitada ou arquivada.")
    if status_atual not in _STATUS_DECISAO_GESTOR:
        raise ConflitoError("A ideia não está em um status que permita rejeição.")

    return _persistir_novo_status(
        ideia, "rejeitada", id_usuario, "REJEITAR",
        f"Ideia '{ideia.titulo}' rejeitada.",
    )


def solicitar_ajustes(id_ideia, dados, id_usuario, perfis):
    ideia = _buscar_ideia_ou_404(id_ideia)
    if not _e_analista(perfis):
        if not _e_gestor(perfis) or not desafio_repository.usuario_e_responsavel(
            ideia.id_desafio, id_usuario
        ):
            raise ProibidoError(
                "Apenas Analista/Hub ou o Gestor responsável pelo desafio pode solicitar ajustes."
            )

    status_atual = _status_normalizado(ideia.status)
    if status_atual not in _STATUS_AJUSTES:
        raise ConflitoError("A ideia não está em um status que permita solicitação de ajustes.")

    motivo = (dados or {}).get("justificativa") or (dados or {}).get("motivo")
    detalhe = f"Solicitação de ajustes para a ideia '{ideia.titulo}'."
    if motivo:
        detalhe = f"{detalhe} Motivo: {motivo}"
    return _persistir_novo_status(ideia, "ajustes", id_usuario, "DEVOLVER", detalhe)


def arquivar(id_ideia, id_usuario, perfis):
    ideia = _buscar_ideia_ou_404(id_ideia)
    _exigir_ver(ideia, id_usuario, perfis)

    status_atual = _status_normalizado(ideia.status)
    if status_atual == "arquivada":
        raise ConflitoError("A ideia já está arquivada.")

    so_autor = (ideia.id_autor == id_usuario
                and not _e_analista(perfis) and not _e_gestor(perfis))
    if so_autor and status_atual not in _STATUS_EDITAVEIS:
        raise ProibidoError(
            "Esta ideia já está em avaliação e só pode ser arquivada por "
            "Gestor ou Analista/Hub.")
    return _persistir_novo_status(
        ideia, "arquivada", id_usuario, "ARQUIVAR",
        f"Ideia '{ideia.titulo}' arquivada.",
    )


def _persistir_novo_status(ideia, novo_status, id_usuario=None, acao=None, detalhes=None):
    try:
        ideia_repository.alterar_status(ideia, novo_status)
        if id_usuario is not None and acao:
            auditoria_service.registrar(id_usuario, "ideia", ideia.id_ideia, acao, detalhes)
        db.session.commit()
        db.session.refresh(ideia)
        return _serializar(ideia)
    except IntegrityError as erro:
        db.session.rollback()
        raise ConflitoError("Não foi possível alterar o status da ideia.") from erro
