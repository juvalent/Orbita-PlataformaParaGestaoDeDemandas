from sqlalchemy import func, or_, select

from app.extensions import db
from app.models import Auditoria, Usuario


def adicionar(auditoria):
    db.session.add(auditoria)
    db.session.flush()
    return auditoria


def buscar_por_id(id_auditoria):
    consulta = (select(Auditoria, Usuario.nome, Usuario.email)
                .join(Usuario, Usuario.id_usuario == Auditoria.id_usuario)
                .where(Auditoria.id_auditoria == id_auditoria))
    return db.session.execute(consulta).first()


def listar(filtros, page, page_size):
    consulta = (select(Auditoria, Usuario.nome, Usuario.email)
                .join(Usuario, Usuario.id_usuario == Auditoria.id_usuario))

    modulo = filtros.get("modulo") or filtros.get("entidade")
    if modulo:
        consulta = consulta.where(func.lower(Auditoria.entidade) == modulo.strip().lower())
    if filtros.get("acao"):
        consulta = consulta.where(func.lower(Auditoria.acao) == filtros["acao"].strip().lower())
    if filtros.get("id_usuario"):
        consulta = consulta.where(Auditoria.id_usuario == filtros["id_usuario"])
    if filtros.get("data_inicio"):
        consulta = consulta.where(Auditoria.data_hora >= filtros["data_inicio"])
    if filtros.get("data_fim"):
        consulta = consulta.where(Auditoria.data_hora <= filtros["data_fim"])
    if filtros.get("q"):
        termo = f"%{filtros['q'].strip()}%"
        consulta = consulta.where(or_(
            Usuario.nome.ilike(termo),
            Auditoria.entidade.ilike(termo),
            Auditoria.acao.ilike(termo),
            Auditoria.detalhes.ilike(termo),
        ))

    total = db.session.scalar(select(func.count()).select_from(consulta.subquery()))
    consulta = (consulta
                .order_by(Auditoria.data_hora.desc(), Auditoria.id_auditoria.desc())
                .limit(page_size)
                .offset((page - 1) * page_size))
    return db.session.execute(consulta).all(), total
