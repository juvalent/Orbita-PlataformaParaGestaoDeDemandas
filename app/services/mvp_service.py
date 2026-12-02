from math import ceil

from sqlalchemy.exc import IntegrityError

from app.errors import ConflitoError, NaoEncontradoError, ProibidoError
from app.extensions import db
from app.models import EvidenciaMvp, Mvp
from app.repositories import desafio_repository, match_repository, mvp_repository, projeto_repository
from app.services import auditoria_service

_PERFIS_ANALISTA = {"analista/hub", "analista", "hub", "administrador", "admin"}
_PERFIS_GESTOR = {"gestor demandante", "gestor"}


def _nomes(perfis):
    return {str(perfil).strip().casefold() for perfil in (perfis or [])}


def _e_analista(perfis):
    return bool(_nomes(perfis) & _PERFIS_ANALISTA)


def _e_gestor(perfis):
    return bool(_nomes(perfis) & _PERFIS_GESTOR)


def _pode_gerenciar_projeto(projeto, id_usuario, perfis):
    if _e_analista(perfis) or projeto.id_responsavel == id_usuario:
        return True
    if _e_gestor(perfis):
        match = match_repository.buscar_por_id(projeto.id_match)
        return bool(match and desafio_repository.usuario_e_responsavel(match.id_desafio, id_usuario))
    return False


def _exigir_acesso_projeto(projeto, id_usuario, perfis):
    if not _pode_gerenciar_projeto(projeto, id_usuario, perfis):
        raise ProibidoError("Você não tem permissão para acessar ou alterar MVPs deste projeto.")


def _serializar_evidencia(evidencia):
    return {
        "id_evidencia": evidencia.id_evidencia,
        "id_mvp": evidencia.id_mvp,
        "id_usuario": evidencia.id_usuario,
        "titulo": evidencia.titulo,
        "descricao": evidencia.descricao,
        "url_anexo": evidencia.url_anexo,
        "data_registro": evidencia.data_registro.isoformat() if evidencia.data_registro else None,
    }


def _serializar(mvp, projeto_titulo=None, quantidade_evidencias=None, evidencias=None):
    if projeto_titulo is None:
        projeto = projeto_repository.buscar_por_id(mvp.id_projeto)
        projeto_titulo = projeto.titulo if projeto else None
    prazo = mvp.data_prazo.isoformat() if mvp.data_prazo else None
    dados = {
        "id_mvp": mvp.id_mvp,
        "codigo": f"MVP-{mvp.id_mvp:04d}",
        "id_projeto": mvp.id_projeto,
        "projeto_titulo": projeto_titulo,
        "objetivo_hipotese": mvp.objetivo_hipotese,
        "objetivo": mvp.objetivo_hipotese,
        "hipotese": mvp.hipotese or mvp.objetivo_hipotese,
        "criterio_sucesso": mvp.criterio_sucesso,
        "metrica": mvp.metrica,
        "data_prazo": prazo,
        "prazo": prazo,
        "status": mvp.status,
        "resultado_validacao": mvp.resultado_validacao,
        "quantidade_evidencias": quantidade_evidencias if quantidade_evidencias is not None else (
            len(evidencias) if evidencias is not None else 0
        ),
        "data_criacao": mvp.data_criacao.isoformat() if mvp.data_criacao else None,
        "data_atualizacao": mvp.data_atualizacao.isoformat() if mvp.data_atualizacao else None,
    }
    if evidencias is not None:
        dados["evidencias"] = [_serializar_evidencia(item) for item in evidencias]
    return dados


def criar(dados, id_usuario, perfis):
    projeto = projeto_repository.buscar_por_id(dados["id_projeto"])
    if projeto is None:
        raise NaoEncontradoError("Projeto não encontrado.")
    _exigir_acesso_projeto(projeto, id_usuario, perfis)

    objetivo_hipotese = (dados.get("objetivo_hipotese") or dados.get("objetivo")
                         or dados.get("hipotese"))
    mvp = Mvp(
        id_projeto=projeto.id_projeto,
        objetivo_hipotese=objetivo_hipotese,
        hipotese=dados.get("hipotese"),
        criterio_sucesso=dados.get("criterio_sucesso"),
        metrica=dados.get("metrica"),
        data_prazo=dados.get("data_prazo"),
        status=dados.get("status", "planejado"),
        resultado_validacao=dados.get("resultado_validacao"),
    )
    try:
        mvp_repository.adicionar(mvp)
        auditoria_service.registrar(
            id_usuario, "mvp", mvp.id_mvp, "CRIACAO",
            f"MVP {mvp.id_mvp} criado para o projeto {projeto.id_projeto} ({projeto.titulo}).",
        )
        db.session.commit()
        db.session.refresh(mvp)
    except IntegrityError as erro:
        db.session.rollback()
        raise ConflitoError("Não foi possível cadastrar o MVP.") from erro

    return _serializar(mvp, projeto.titulo, evidencias=[])


def listar(filtros, page, page_size, id_usuario, perfis):
    escopo_usuario = None if _e_analista(perfis) else id_usuario
    linhas, total = mvp_repository.listar(filtros, page, page_size, escopo_usuario)
    contagens = mvp_repository.contar_evidencias_por_mvps(mvp.id_mvp for mvp, _ in linhas)
    return {
        "items": [
            _serializar(mvp, projeto_titulo, contagens.get(mvp.id_mvp, 0))
            for mvp, projeto_titulo in linhas
        ],
        "page": page,
        "page_size": page_size,
        "total": total,
        "pages": ceil(total / page_size) if total else 0,
    }


def obter(id_mvp, id_usuario, perfis):
    mvp = mvp_repository.buscar_por_id(id_mvp)
    if mvp is None:
        raise NaoEncontradoError("MVP não encontrado.")
    projeto = projeto_repository.buscar_por_id(mvp.id_projeto)
    _exigir_acesso_projeto(projeto, id_usuario, perfis)
    evidencias = mvp_repository.listar_evidencias(mvp.id_mvp)
    return _serializar(mvp, projeto.titulo if projeto else None, evidencias=evidencias)


def atualizar(id_mvp, dados, id_usuario, perfis):
    mvp = mvp_repository.buscar_por_id(id_mvp)
    if mvp is None:
        raise NaoEncontradoError("MVP não encontrado.")
    projeto = projeto_repository.buscar_por_id(mvp.id_projeto)
    _exigir_acesso_projeto(projeto, id_usuario, perfis)

    campos = {}
    for chave in ("objetivo_hipotese", "hipotese", "criterio_sucesso", "metrica",
                  "data_prazo", "status", "resultado_validacao"):
        if chave in dados:
            campos[chave] = dados[chave]
    if "objetivo" in dados and "objetivo_hipotese" not in campos:
        campos["objetivo_hipotese"] = dados["objetivo"]

    try:
        mvp_repository.atualizar(mvp, campos)
        auditoria_service.registrar(
            id_usuario, "mvp", mvp.id_mvp, "ATUALIZACAO",
            "MVP atualizado: " + ", ".join(sorted(campos.keys())) + ".",
        )
        db.session.commit()
        db.session.refresh(mvp)
    except IntegrityError as erro:
        db.session.rollback()
        raise ConflitoError("Não foi possível atualizar o MVP.") from erro

    evidencias = mvp_repository.listar_evidencias(mvp.id_mvp)
    return _serializar(mvp, projeto.titulo if projeto else None, evidencias=evidencias)


def registrar_evidencia(id_mvp, dados, id_usuario, perfis):
    mvp = mvp_repository.buscar_por_id(id_mvp)
    if mvp is None:
        raise NaoEncontradoError("MVP não encontrado.")
    projeto = projeto_repository.buscar_por_id(mvp.id_projeto)
    _exigir_acesso_projeto(projeto, id_usuario, perfis)

    evidencia = EvidenciaMvp(
        id_mvp=mvp.id_mvp,
        id_usuario=id_usuario,
        titulo=dados["titulo"],
        descricao=dados.get("descricao"),
        url_anexo=dados.get("url_anexo"),
    )
    try:
        mvp_repository.adicionar_evidencia(evidencia)
        auditoria_service.registrar(
            id_usuario, "mvp", mvp.id_mvp, "REGISTRO_EVIDENCIA",
            f"Evidência '{evidencia.titulo}' anexada ao MVP {mvp.id_mvp}.",
        )
        db.session.commit()
        db.session.refresh(evidencia)
    except IntegrityError as erro:
        db.session.rollback()
        raise ConflitoError("Não foi possível registrar a evidência do MVP.") from erro

    return _serializar_evidencia(evidencia)


def listar_evidencias(id_mvp, id_usuario, perfis):
    mvp = mvp_repository.buscar_por_id(id_mvp)
    if mvp is None:
        raise NaoEncontradoError("MVP não encontrado.")
    projeto = projeto_repository.buscar_por_id(mvp.id_projeto)
    _exigir_acesso_projeto(projeto, id_usuario, perfis)
    return [_serializar_evidencia(item) for item in mvp_repository.listar_evidencias(mvp.id_mvp)]
