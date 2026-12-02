from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.extensions import Base


class Resultado(Base):
    __tablename__ = "resultado"

    id_resultado: Mapped[int] = mapped_column(primary_key=True)
    id_projeto: Mapped[int] = mapped_column(ForeignKey("projeto.id_projeto"), nullable=False)
    id_mvp: Mapped[Optional[int]] = mapped_column(ForeignKey("mvp.id_mvp"), nullable=True)
    indicador: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    valor_esperado: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    valor_alcancado: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="Pendente")
    descricao: Mapped[str] = mapped_column(Text, nullable=False)
    observacao: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    data_registro: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    data_atualizacao: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())
