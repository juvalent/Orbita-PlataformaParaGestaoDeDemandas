from datetime import date, datetime
from typing import Optional

from sqlalchemy import Date, DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.extensions import Base


class Mvp(Base):
    __tablename__ = "mvp"

    id_mvp: Mapped[int] = mapped_column(primary_key=True)
    id_projeto: Mapped[int] = mapped_column(ForeignKey("projeto.id_projeto"), nullable=False)
    objetivo_hipotese: Mapped[str] = mapped_column(Text, nullable=False)
    hipotese: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    criterio_sucesso: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    metrica: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    data_prazo: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="planejado")
    resultado_validacao: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    data_criacao: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    data_atualizacao: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())
