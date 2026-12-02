from sqlalchemy import text

from app import create_app
from app.extensions import db

_MIGRACOES_POSTGRES = (
    "ALTER TABLE desafio ADD COLUMN IF NOT EXISTS resumo VARCHAR(300)",
    "ALTER TABLE desafio ALTER COLUMN impacto TYPE TEXT",
    "ALTER TABLE projeto ADD COLUMN IF NOT EXISTS data_prazo DATE",
    "ALTER TABLE mvp ADD COLUMN IF NOT EXISTS hipotese TEXT",
    "ALTER TABLE mvp ADD COLUMN IF NOT EXISTS criterio_sucesso TEXT",
    "ALTER TABLE mvp ADD COLUMN IF NOT EXISTS metrica VARCHAR(200)",
    "ALTER TABLE mvp ADD COLUMN IF NOT EXISTS data_prazo DATE",
    "ALTER TABLE mvp ADD COLUMN IF NOT EXISTS data_atualizacao TIMESTAMP DEFAULT NOW()",
    "ALTER TABLE resultado ALTER COLUMN id_mvp DROP NOT NULL",
    "ALTER TABLE resultado ADD COLUMN IF NOT EXISTS indicador VARCHAR(150)",
    "ALTER TABLE resultado ADD COLUMN IF NOT EXISTS valor_esperado VARCHAR(200)",
    "ALTER TABLE resultado ADD COLUMN IF NOT EXISTS valor_alcancado VARCHAR(200)",
    "ALTER TABLE resultado ADD COLUMN IF NOT EXISTS status VARCHAR(30) DEFAULT 'Pendente' NOT NULL",
    "ALTER TABLE resultado ADD COLUMN IF NOT EXISTS data_atualizacao TIMESTAMP DEFAULT NOW()",
)

app = create_app()

with app.app_context():
    if db.engine.dialect.name == "postgresql":
        # pgvector precisa existir antes das tabelas ai_* (coluna VECTOR e índice HNSW)
        db.session.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        db.session.commit()
    db.create_all()
    if db.engine.dialect.name == "postgresql":
        for sql in _MIGRACOES_POSTGRES:
            db.session.execute(text(sql))
        db.session.commit()
    print("Tabelas criadas com sucesso!")
