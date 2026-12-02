from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.extensions import Base


class EvidenciaResultado(Base):
    __tablename__ = "evidencia_resultado"

    id_evidencia: Mapped[int] = mapped_column(primary_key=True)
    id_resultado: Mapped[int] = mapped_column(ForeignKey("resultado.id_resultado"), nullable=False)
    id_usuario: Mapped[int] = mapped_column(ForeignKey("usuario.id_usuario"), nullable=False)
    titulo: Mapped[str] = mapped_column(String(150), nullable=False)
    descricao: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    url_anexo: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    data_registro: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
