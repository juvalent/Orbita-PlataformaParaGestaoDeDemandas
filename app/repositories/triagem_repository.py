from sqlalchemy import func, select

from app.extensions import db
from app.models import Desafio, Ideia, MatchIdeiaDesafio, Projeto, Triagem

# soma dos critérios; o esforço entra invertido (6 - esforço), pois quanto maior o esforço, menor a prioridade
_SOMA = (Triagem.impacto + Triagem.urgencia + Triagem.viabilidade
         + Triagem.alinhamento + (6 - Triagem.esforco))


def _consulta():
    return (select(Triagem, MatchIdeiaDesafio.id_desafio, MatchIdeiaDesafio.id_ideia)
            .join(MatchIdeiaDesafio, MatchIdeiaDesafio.id_match == Triagem.id_match))


def buscar_por_id(id_triagem):
    return db.session.execute(
        _consulta().where(Triagem.id_triagem == id_triagem)).first()


def listar(filtros, page, page_size):
    consulta = _consulta()

    if filtros.get("id_match"):
        consulta = consulta.where(Triagem.id_match == filtros["id_match"])
    if filtros.get("id_desafio"):
        consulta = consulta.where(MatchIdeiaDesafio.id_desafio == filtros["id_desafio"])
    if filtros.get("decisao"):
        consulta = consulta.where(Triagem.decisao == filtros["decisao"])

    total = db.session.scalar(
        select(func.count()).select_from(consulta.subquery()))

    if filtros.get("ordenar") == "pontuacao":
        consulta = consulta.order_by(_SOMA.desc(), Triagem.data_avaliacao.desc(), Triagem.id_triagem.desc())
    else:
        consulta = consulta.order_by(Triagem.data_avaliacao.desc(), Triagem.id_triagem.desc())

    consulta = consulta.limit(page_size).offset((page - 1) * page_size)
    return db.session.execute(consulta).all(), total


def fila_triagem():
    ja_convertidos = select(Projeto.id_match)
    consulta = (select(MatchIdeiaDesafio, Ideia, Desafio)
                .join(Ideia, Ideia.id_ideia == MatchIdeiaDesafio.id_ideia)
                .join(Desafio, Desafio.id_desafio == MatchIdeiaDesafio.id_desafio)
                .where(
                    MatchIdeiaDesafio.status_match == "VALIDADO",
                    func.lower(Ideia.status).notin_(("arquivada", "rejeitada", "reprovada")),
                    MatchIdeiaDesafio.id_match.not_in(ja_convertidos),
                )
                .order_by(MatchIdeiaDesafio.data_validacao.desc(), MatchIdeiaDesafio.id_match.desc()))
    return db.session.execute(consulta).all()


def ultimas_triagens_por_matches(ids_match):
    ids = set(ids_match)
    if not ids:
        return {}
    consulta = (select(Triagem)
                .where(Triagem.id_match.in_(ids))
                .order_by(Triagem.data_avaliacao.desc(), Triagem.id_triagem.desc()))
    resultado = {}
    for item in db.session.scalars(consulta):
        if item.id_match not in resultado:
            resultado[item.id_match] = item
    return resultado


def adicionar(triagem):
    db.session.add(triagem)
    db.session.flush()
    return triagem
