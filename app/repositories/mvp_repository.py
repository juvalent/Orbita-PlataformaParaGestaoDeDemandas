from sqlalchemy import func, or_, select

from app.extensions import db
from app.models import Desafio, EvidenciaMvp, MatchIdeiaDesafio, Mvp, Projeto


def buscar_por_id(id_mvp):
    return db.session.get(Mvp, id_mvp)


def listar(filtros, page, page_size, id_responsavel=None):
    consulta = (select(Mvp, Projeto.titulo)
                .join(Projeto, Projeto.id_projeto == Mvp.id_projeto))

    if id_responsavel is not None:
        consulta = (consulta
                    .join(MatchIdeiaDesafio, MatchIdeiaDesafio.id_match == Projeto.id_match)
                    .join(Desafio, Desafio.id_desafio == MatchIdeiaDesafio.id_desafio)
                    .where(or_(Projeto.id_responsavel == id_responsavel,
                               Desafio.id_responsavel == id_responsavel)))

    if filtros.get("id_projeto"):
        consulta = consulta.where(Mvp.id_projeto == filtros["id_projeto"])
    if filtros.get("status"):
        consulta = consulta.where(func.lower(Mvp.status) == filtros["status"].strip().lower())
    if filtros.get("q"):
        termo = f"%{filtros['q'].strip()}%"
        consulta = consulta.where(or_(
            Mvp.objetivo_hipotese.ilike(termo),
            Mvp.hipotese.ilike(termo),
            Mvp.metrica.ilike(termo),
            Projeto.titulo.ilike(termo),
        ))

    total = db.session.scalar(select(func.count()).select_from(consulta.subquery()))
    consulta = (consulta
                .order_by(Mvp.data_criacao.desc(), Mvp.id_mvp.desc())
                .limit(page_size)
                .offset((page - 1) * page_size))
    return db.session.execute(consulta).all(), total


def adicionar(mvp):
    db.session.add(mvp)
    db.session.flush()
    return mvp


def atualizar(mvp, campos):
    for nome, valor in campos.items():
        setattr(mvp, nome, valor)
    db.session.flush()
    return mvp


def listar_evidencias(id_mvp):
    consulta = (select(EvidenciaMvp)
                .where(EvidenciaMvp.id_mvp == id_mvp)
                .order_by(EvidenciaMvp.data_registro.desc(), EvidenciaMvp.id_evidencia.desc()))
    return list(db.session.scalars(consulta))


def contar_evidencias_por_mvps(ids_mvp):
    ids = set(ids_mvp)
    if not ids:
        return {}
    consulta = (select(EvidenciaMvp.id_mvp, func.count(EvidenciaMvp.id_evidencia))
                .where(EvidenciaMvp.id_mvp.in_(ids))
                .group_by(EvidenciaMvp.id_mvp))
    return dict(db.session.execute(consulta).all())


def adicionar_evidencia(evidencia):
    db.session.add(evidencia)
    db.session.flush()
    return evidencia
