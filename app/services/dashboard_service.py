from collections import Counter

from sqlalchemy import select

from app.errors import ProibidoError
from app.extensions import db
from app.models import (Auditoria, Desafio, Ideia, MatchIdeiaDesafio, Mvp,
                        Projeto, Resultado, Triagem, Usuario)
from app.schemas.projeto_schema import ETAPAS_KANBAN

_PERFIS_ANALISTA = {"analista/hub", "analista", "hub", "administrador", "admin"}
_PERFIS_GESTOR = {"gestor demandante", "gestor"}


def _nomes(perfis):
    return {str(perfil).strip().casefold() for perfil in (perfis or [])}


def _e_analista(perfis):
    return bool(_nomes(perfis) & _PERFIS_ANALISTA)


def _e_gestor(perfis):
    return bool(_nomes(perfis) & _PERFIS_GESTOR)


def _exigir_gestor_ou_analista(perfis):
    if not (_e_analista(perfis) or _e_gestor(perfis)):
        raise ProibidoError("Apenas Gestor Demandante ou Analista/Hub pode acessar o dashboard.")


def _norm(texto):
    return (texto or "").strip().casefold().replace("-", "_")


def resumo(id_usuario, perfis):
    _exigir_gestor_ou_analista(perfis)
    analista = _e_analista(perfis)

    if analista:
        desafios = list(db.session.scalars(select(Desafio)))
        ideias = list(db.session.scalars(select(Ideia)))
        matches = list(db.session.scalars(select(MatchIdeiaDesafio)))
        projetos = list(db.session.scalars(select(Projeto)))
        mvps = list(db.session.scalars(select(Mvp)))
        resultados = list(db.session.scalars(select(Resultado)))
    else:
        desafios = list(db.session.scalars(
            select(Desafio).where(Desafio.id_responsavel == id_usuario)))
        ids_desafios = {d.id_desafio for d in desafios}
        ideias = list(db.session.scalars(
            select(Ideia).where(
                (Ideia.id_autor == id_usuario) | (Ideia.id_desafio.in_(ids_desafios))
            ) if ids_desafios else select(Ideia).where(Ideia.id_autor == id_usuario)
        ))
        matches = list(db.session.scalars(
            select(MatchIdeiaDesafio).where(MatchIdeiaDesafio.id_desafio.in_(ids_desafios))
        )) if ids_desafios else []
        ids_matches = {m.id_match for m in matches}
        projetos = list(db.session.scalars(
            select(Projeto).where(
                (Projeto.id_responsavel == id_usuario) | (Projeto.id_match.in_(ids_matches))
            ) if ids_matches else select(Projeto).where(Projeto.id_responsavel == id_usuario)
        ))
        ids_projetos = {p.id_projeto for p in projetos}
        mvps = list(db.session.scalars(
            select(Mvp).where(Mvp.id_projeto.in_(ids_projetos))
        )) if ids_projetos else []
        resultados = list(db.session.scalars(
            select(Resultado).where(Resultado.id_projeto.in_(ids_projetos))
        )) if ids_projetos else []

    ideias_por_id = {i.id_ideia: i for i in ideias}
    categorias_desafios = {d.id_desafio: d.categoria for d in desafios}
    faltantes = {i.id_desafio for i in ideias
                 if i.id_desafio and i.id_desafio not in categorias_desafios}
    if faltantes:
        for id_d, cat in db.session.execute(
            select(Desafio.id_desafio, Desafio.categoria).where(Desafio.id_desafio.in_(faltantes))
        ).all():
            categorias_desafios[id_d] = cat

    matches_triados = set(db.session.scalars(select(Triagem.id_match)))
    validados = [m for m in matches if m.status_match == "VALIDADO"]
    triagem_pendente = {
        m.id_ideia for m in validados
        if m.id_match not in matches_triados
        and _norm(ideias_por_id.get(m.id_ideia).status if m.id_ideia in ideias_por_id else "")
        not in {"arquivada", "rejeitada", "reprovada"}
    }

    desafios_por_status = Counter((d.status or "aberto").strip() for d in desafios)
    categorias_ideias = Counter(
        (i.categoria or categorias_desafios.get(i.id_desafio) or "Não informada").strip()
        or "Não informada"
        for i in ideias
    )
    projetos_por_status = Counter(p.status_kanban for p in projetos)
    match_para_desafio = {m.id_match: m.id_desafio for m in matches}

    ultimas_auditorias = db.session.execute(
        select(Auditoria, Usuario.nome)
        .join(Usuario, Usuario.id_usuario == Auditoria.id_usuario)
        .order_by(Auditoria.data_hora.desc(), Auditoria.id_auditoria.desc())
        .limit(10)
    ).all()

    return {
        "indicadores": {
            "desafios_ativos": sum(1 for d in desafios if _norm(d.status) in {"aberto", "ativo"}),
            "total_desafios": len(desafios),
            "ideias_registradas": len(ideias),
            "ideias_em_triagem": sum(
                1 for i in ideias if _norm(i.status) in {"em_avaliacao", "em avaliação", "em_triagem", "em triagem"}
            ),
            "match_pendente": sum(1 for m in matches if m.status_match == "PENDENTE"),
            "triagem_pendente": len(triagem_pendente),
            "projetos_ativos": sum(1 for p in projetos if p.status_kanban != "Concluído"),
            "total_projetos": len(projetos),
            "mvps_em_validacao": sum(
                1 for m in mvps if _norm(m.status) in {"planejado", "em_andamento", "em andamento"}
            ),
            "total_mvps": len(mvps),
            "resultados_registrados": len(resultados),
        },
        "desafios_por_status": [
            {"status": k, "total": v} for k, v in sorted(desafios_por_status.items())
        ],
        "ideias_por_categoria": [
            {"categoria": k, "total": v}
            for k, v in categorias_ideias.most_common()
        ],
        "projetos_por_status": [
            {"etapa": etapa, "total": projetos_por_status.get(etapa, 0)}
            for etapa in ETAPAS_KANBAN
        ],
        "funil": {
            "desafios_cadastrados": len(desafios),
            "com_ideias_vinculadas": len({i.id_desafio for i in ideias if i.id_desafio}),
            "apos_match_confirmado": len({m.id_desafio for m in validados}),
            "em_triagem": len({
                i.id_desafio for i in ideias
                if i.id_desafio and _norm(i.status) in {"em_avaliacao", "em avaliação", "em_triagem", "em triagem"}
            }),
            "aprovados_para_projeto": len({
                i.id_desafio for i in ideias if i.id_desafio and _norm(i.status) == "aprovada"
            }),
            "concluidos": len({
                match_para_desafio[p.id_match] for p in projetos
                if p.status_kanban == "Concluído" and p.id_match in match_para_desafio
            }),
        },
        "atividades_recentes": [
            {
                "id_auditoria": aud.id_auditoria,
                "usuario": nome_usuario,
                "modulo": aud.entidade,
                "acao": aud.acao,
                "id_registro": aud.id_registro,
                "descricao": aud.detalhes,
                "data_hora": aud.data_hora.isoformat() if aud.data_hora else None,
            }
            for aud, nome_usuario in ultimas_auditorias
        ],
    }
