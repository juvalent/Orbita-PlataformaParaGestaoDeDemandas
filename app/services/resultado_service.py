from math import ceil

from sqlalchemy.exc import IntegrityError

from app.errors import ConflitoError, NaoEncontradoError, ProibidoError
from app.extensions import db
from app.models import EvidenciaResultado, Resultado
from app.repositories import (desafio_repository, match_repository, mvp_repository,
                              projeto_repository, resultado_repository)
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
        raise ProibidoError("Você não tem permissão para acessar ou alterar resultados deste projeto.")


def _serializar_evidencia(evidencia):
    return {
        "id_evidencia": evidencia.id_evidencia,
        "id_resultado": evidencia.id_resultado,
        "id_usuario": evidencia.id_usuario,
        "titulo": evidencia.titulo,
        "descricao": evidencia.descricao,
        "url_anexo": evidencia.url_anexo,
        "data_registro": evidencia.data_registro.isoformat() if evidencia.data_registro else None,
    }


def _serializar(resultado, projeto_titulo=None, quantidade_evidencias=None, evidencias=None):
    if projeto_titulo is None:
        projeto = projeto_repository.buscar_por_id(resultado.id_projeto)
        projeto_titulo = projeto.titulo if projeto else None
    dados = {
        "id_resultado": resultado.id_resultado,
        "codigo": f"RES-{resultado.id_resultado:04d}",
        "id_projeto": resultado.id_projeto,
        "projeto_titulo": projeto_titulo,
        "id_mvp": resultado.id_mvp,
        "indicador": resultado.indicador,
        "valor_esperado": resultado.valor_esperado,
        "esperado": resultado.valor_esperado,
        "valor_alcancado": resultado.valor_alcancado,
        "alcancado": resultado.valor_alcancado,
        "status": resultado.status,
        "descricao": resultado.descricao,
        "observacao": resultado.observacao,
        "quantidade_evidencias": quantidade_evidencias if quantidade_evidencias is not None else (
            len(evidencias) if evidencias is not None else 0
        ),
        "data_registro": resultado.data_registro.isoformat() if resultado.data_registro else None,
        "data_atualizacao": resultado.data_atualizacao.isoformat() if resultado.data_atualizacao else None,
    }
    if evidencias is not None:
        dados["evidencias"] = [_serializar_evidencia(item) for item in evidencias]
    return dados


def _montar_descricao(dados):
    if dados.get("descricao"):
        return dados["descricao"]
    partes = [dados.get("indicador") or "Resultado"]
    if dados.get("valor_esperado"):
        partes.append(f"Esperado: {dados['valor_esperado']}")
    if dados.get("valor_alcancado"):
        partes.append(f"Alcançado: {dados['valor_alcancado']}")
    return " | ".join(partes)


def criar(dados, id_usuario, perfis):
    projeto = projeto_repository.buscar_por_id(dados["id_projeto"])
    if projeto is None:
        raise NaoEncontradoError("Projeto não encontrado.")
    _exigir_acesso_projeto(projeto, id_usuario, perfis)

    id_mvp = dados.get("id_mvp")
    if id_mvp is not None:
        mvp = mvp_repository.buscar_por_id(id_mvp)
        if mvp is None:
            raise NaoEncontradoError("MVP não encontrado.")
        if mvp.id_projeto != projeto.id_projeto:
            raise ConflitoError("O MVP informado não pertence a este projeto.")

    resultado = Resultado(
        id_projeto=projeto.id_projeto,
        id_mvp=id_mvp,
        indicador=dados.get("indicador"),
        valor_esperado=dados.get("valor_esperado"),
        valor_alcancado=dados.get("valor_alcancado"),
        status=dados.get("status", "Pendente"),
        descricao=_montar_descricao(dados),
        observacao=dados.get("observacao"),
    )
    try:
        resultado_repository.adicionar(resultado)
        auditoria_service.registrar(
            id_usuario, "resultado", resultado.id_resultado, "CRIACAO",
            f"Resultado {resultado.id_resultado} registrado para o projeto {projeto.id_projeto} ({projeto.titulo}).",
        )
        db.session.commit()
        db.session.refresh(resultado)
    except IntegrityError as erro:
        db.session.rollback()
        raise ConflitoError("Não foi possível registrar o resultado.") from erro

    return _serializar(resultado, projeto.titulo, evidencias=[])


def listar(filtros, page, page_size, id_usuario, perfis):
    escopo_usuario = None if _e_analista(perfis) else id_usuario
    linhas, total = resultado_repository.listar(filtros, page, page_size, escopo_usuario)
    contagens = resultado_repository.contar_evidencias_por_resultados(
        res.id_resultado for res, _ in linhas)
    return {
        "items": [
            _serializar(res, projeto_titulo, contagens.get(res.id_resultado, 0))
            for res, projeto_titulo in linhas
        ],
        "page": page,
        "page_size": page_size,
        "total": total,
        "pages": ceil(total / page_size) if total else 0,
    }


def obter(id_resultado, id_usuario, perfis):
    resultado = resultado_repository.buscar_por_id(id_resultado)
    if resultado is None:
        raise NaoEncontradoError("Resultado não encontrado.")
    projeto = projeto_repository.buscar_por_id(resultado.id_projeto)
    _exigir_acesso_projeto(projeto, id_usuario, perfis)
    evidencias = resultado_repository.listar_evidencias(resultado.id_resultado)
    return _serializar(resultado, projeto.titulo if projeto else None, evidencias=evidencias)


def atualizar(id_resultado, dados, id_usuario, perfis):
    resultado = resultado_repository.buscar_por_id(id_resultado)
    if resultado is None:
        raise NaoEncontradoError("Resultado não encontrado.")
    projeto = projeto_repository.buscar_por_id(resultado.id_projeto)
    _exigir_acesso_projeto(projeto, id_usuario, perfis)

    if "id_mvp" in dados and dados["id_mvp"] is not None:
        mvp = mvp_repository.buscar_por_id(dados["id_mvp"])
        if mvp is None:
            raise NaoEncontradoError("MVP não encontrado.")
        if mvp.id_projeto != projeto.id_projeto:
            raise ConflitoError("O MVP informado não pertence a este projeto.")

    try:
        resultado_repository.atualizar(resultado, dados)
        auditoria_service.registrar(
            id_usuario, "resultado", resultado.id_resultado, "ATUALIZACAO",
            "Resultado atualizado: " + ", ".join(sorted(dados.keys())) + ".",
        )
        db.session.commit()
        db.session.refresh(resultado)
    except IntegrityError as erro:
        db.session.rollback()
        raise ConflitoError("Não foi possível atualizar o resultado.") from erro

    evidencias = resultado_repository.listar_evidencias(resultado.id_resultado)
    return _serializar(resultado, projeto.titulo if projeto else None, evidencias=evidencias)


def registrar_evidencia(id_resultado, dados, id_usuario, perfis):
    resultado = resultado_repository.buscar_por_id(id_resultado)
    if resultado is None:
        raise NaoEncontradoError("Resultado não encontrado.")
    projeto = projeto_repository.buscar_por_id(resultado.id_projeto)
    _exigir_acesso_projeto(projeto, id_usuario, perfis)

    evidencia = EvidenciaResultado(
        id_resultado=resultado.id_resultado,
        id_usuario=id_usuario,
        titulo=dados["titulo"],
        descricao=dados.get("descricao"),
        url_anexo=dados.get("url_anexo"),
    )
    try:
        resultado_repository.adicionar_evidencia(evidencia)
        auditoria_service.registrar(
            id_usuario, "resultado", resultado.id_resultado, "REGISTRO_EVIDENCIA",
            f"Evidência '{evidencia.titulo}' anexada ao resultado {resultado.id_resultado}.",
        )
        db.session.commit()
        db.session.refresh(evidencia)
    except IntegrityError as erro:
        db.session.rollback()
        raise ConflitoError("Não foi possível registrar a evidência do resultado.") from erro

    return _serializar_evidencia(evidencia)


def listar_evidencias(id_resultado, id_usuario, perfis):
    resultado = resultado_repository.buscar_por_id(id_resultado)
    if resultado is None:
        raise NaoEncontradoError("Resultado não encontrado.")
    projeto = projeto_repository.buscar_por_id(resultado.id_projeto)
    _exigir_acesso_projeto(projeto, id_usuario, perfis)
    return [_serializar_evidencia(item)
            for item in resultado_repository.listar_evidencias(resultado.id_resultado)]
