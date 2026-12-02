from math import ceil

from sqlalchemy.exc import IntegrityError

from app.errors import ConflitoError, NaoEncontradoError, ProibidoError
from app.extensions import db
from app.models import Triagem
from app.repositories import ideia_repository, match_repository, triagem_repository
from app.services import auditoria_service

_PERFIS_ANALISTA = {"analista/hub", "analista", "hub", "administrador",
                    "admin"}
_STATUS_TRIAGEM_EM_AVALIACAO = {"submetida", "nova", "aceita", "em_match", "ajustes"}
_STATUS_APROVAVEIS = {"submetida", "nova", "aceita", "em_avaliacao", "em avaliação"}


def _e_analista(perfis):
    nomes = {str(perfil).strip().casefold() for perfil in (perfis or [])}
    return bool(nomes & _PERFIS_ANALISTA)


def _exigir_analista(perfis):
    if not _e_analista(perfis):
        raise ProibidoError("Apenas o Analista/Hub pode realizar esta ação.")


def _pontuacao(triagem):
    """Média de 1 a 5 dos critérios; o esforço entra invertido. Só ordena, não decide."""
    soma = (triagem.impacto + triagem.urgencia + triagem.viabilidade
            + triagem.alinhamento + (6 - triagem.esforco))
    return round(soma / 5, 2)


def _triagem_para_dict(triagem, id_desafio, id_ideia):
    return {
        "id_triagem": triagem.id_triagem,
        "id_match": triagem.id_match,
        "id_desafio": id_desafio,
        "id_ideia": id_ideia,
        "id_avaliador": triagem.id_avaliador,
        "impacto": triagem.impacto,
        "urgencia": triagem.urgencia,
        "viabilidade": triagem.viabilidade,
        "alinhamento": triagem.alinhamento,
        "esforco": triagem.esforco,
        "pontuacao": _pontuacao(triagem),
        "parecer": triagem.parecer,
        "decisao": triagem.decisao,
        "data_avaliacao": triagem.data_avaliacao.isoformat()
    }


def registrar(dados, id_usuario, perfis):
    _exigir_analista(perfis)
    match = match_repository.buscar_por_id(dados["id_match"])
    if not match:
        raise NaoEncontradoError("Match não encontrado.")
    if match.status_match != "VALIDADO":
        raise ConflitoError("Só é possível triar um match validado.")
    ideia = ideia_repository.buscar_por_id(match.id_ideia)
    status_atual = (ideia.status or "").strip().casefold().replace("-", "_")
    if status_atual in ("arquivada", "rejeitada"):
        raise ConflitoError("Não é possível triar uma ideia arquivada ou rejeitada.")

    decisao = dados.get("decisao")
    try:
        triagem = triagem_repository.adicionar(Triagem(
            id_match=match.id_match,
            id_avaliador=id_usuario,
            impacto=dados["impacto"],
            urgencia=dados["urgencia"],
            viabilidade=dados["viabilidade"],
            alinhamento=dados["alinhamento"],
            esforco=dados["esforco"],
            parecer=dados["parecer"],
            decisao=decisao
        ))
        if status_atual != "aprovada":
            if decisao == "ajustes":
                ideia_repository.alterar_status(ideia, "ajustes")
            elif decisao == "reprovada":
                ideia_repository.alterar_status(ideia, "reprovada")
            elif status_atual in _STATUS_TRIAGEM_EM_AVALIACAO:
                ideia_repository.alterar_status(ideia, "em_avaliacao")

        auditoria_service.registrar(
            id_usuario, "triagem", triagem.id_triagem, "TRIAGEM",
            f"Triagem registrada para match {match.id_match} (decisão: {decisao or 'sem decisão'}).",
        )
        db.session.commit()
        db.session.refresh(triagem)
    except IntegrityError:
        db.session.rollback()
        raise ConflitoError("Não foi possível registrar a triagem com os dados informados.")

    return _triagem_para_dict(triagem, match.id_desafio, match.id_ideia)


def fila(perfis):
    _exigir_analista(perfis)
    linhas = triagem_repository.fila_triagem()
    ultimas = triagem_repository.ultimas_triagens_por_matches(
        match.id_match for match, _, _ in linhas)

    itens = []
    for match, ideia, desafio in linhas:
        ultima = ultimas.get(match.id_match)
        status_norm = (ideia.status or "").strip().casefold().replace("-", "_")
        itens.append({
            "id_match": match.id_match,
            "id_ideia": ideia.id_ideia,
            "codigo": ideia.codigo,
            "titulo": ideia.titulo,
            "descricao": ideia.descricao,
            "status": ideia.status,
            "area": ideia.area,
            "categoria": ideia.categoria or desafio.categoria,
            "id_desafio": desafio.id_desafio,
            "desafio_titulo": desafio.titulo,
            "ja_triada": ultima is not None,
            "decisao_triagem": ultima.decisao if ultima else None,
            "pontuacao": _pontuacao(ultima) if ultima else None,
            "pode_aprovar": bool(ultima and ultima.decisao == "aprovada"
                                 and status_norm in _STATUS_APROVAVEIS),
        })
    return {"items": itens, "total": len(itens)}


def listar(filtros, page, page_size, perfis):
    _exigir_analista(perfis)
    linhas, total = triagem_repository.listar(filtros, page, page_size)
    return {
        "items": [_triagem_para_dict(*linha) for linha in linhas],
        "page": page,
        "page_size": page_size,
        "total": total,
        "pages": ceil(total / page_size) if total else 0
    }


def obter(id_triagem, perfis):
    _exigir_analista(perfis)
    linha = triagem_repository.buscar_por_id(id_triagem)
    if not linha:
        raise NaoEncontradoError("Triagem não encontrada.")
    return _triagem_para_dict(*linha)
