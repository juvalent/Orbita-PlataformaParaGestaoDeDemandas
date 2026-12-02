from sqlalchemy import func, or_, select

from app.extensions import db
from app.models import Desafio, EvidenciaResultado, MatchIdeiaDesafio, Projeto, Resultado


def buscar_por_id(id_resultado):
    return db.session.get(Resultado, id_resultado)


def listar(filtros, page, page_size, id_responsavel=None):
    consulta = (select(Resultado, Projeto.titulo)
                .join(Projeto, Projeto.id_projeto == Resultado.id_projeto))

    if id_responsavel is not None:
        consulta = (consulta
                    .join(MatchIdeiaDesafio, MatchIdeiaDesafio.id_match == Projeto.id_match)
                    .join(Desafio, Desafio.id_desafio == MatchIdeiaDesafio.id_desafio)
                    .where(or_(Projeto.id_responsavel == id_responsavel,
                               Desafio.id_responsavel == id_responsavel)))

    if filtros.get("id_projeto"):
        consulta = consulta.where(Resultado.id_projeto == filtros["id_projeto"])
    if filtros.get("id_mvp"):
        consulta = consulta.where(Resultado.id_mvp == filtros["id_mvp"])
    if filtros.get("status"):
        consulta = consulta.where(func.lower(Resultado.status) == filtros["status"].strip().lower())
    if filtros.get("q"):
        termo = f"%{filtros['q'].strip()}%"
        consulta = consulta.where(or_(
            Resultado.indicador.ilike(termo),
            Resultado.descricao.ilike(termo),
            Resultado.observacao.ilike(termo),
            Projeto.titulo.ilike(termo),
        ))

    total = db.session.scalar(select(func.count()).select_from(consulta.subquery()))
    consulta = (consulta
                .order_by(Resultado.data_registro.desc(), Resultado.id_resultado.desc())
                .limit(page_size)
                .offset((page - 1) * page_size))
    return db.session.execute(consulta).all(), total


def adicionar(resultado):
    db.session.add(resultado)
    db.session.flush()
    return resultado


def atualizar(resultado, campos):
    for nome, valor in campos.items():
        setattr(resultado, nome, valor)
    db.session.flush()
    return resultado


def listar_evidencias(id_resultado):
    consulta = (select(EvidenciaResultado)
                .where(EvidenciaResultado.id_resultado == id_resultado)
                .order_by(EvidenciaResultado.data_registro.desc(),
                          EvidenciaResultado.id_evidencia.desc()))
    return list(db.session.scalars(consulta))


def contar_evidencias_por_resultados(ids_resultado):
    ids = set(ids_resultado)
    if not ids:
        return {}
    consulta = (select(EvidenciaResultado.id_resultado, func.count(EvidenciaResultado.id_evidencia))
                .where(EvidenciaResultado.id_resultado.in_(ids))
                .group_by(EvidenciaResultado.id_resultado))
    return dict(db.session.execute(consulta).all())


def adicionar_evidencia(evidencia):
    db.session.add(evidencia)
    db.session.flush()
    return evidencia
