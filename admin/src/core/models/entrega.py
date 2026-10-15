from src.core.database import Base
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import ForeignKey, DateTime
from datetime import datetime, timezone

class Entrega(Base):
    """Modelo para representar las entregas de pedidos."""
    __tablename__ = "entregas"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    entregado_por: Mapped[int] = mapped_column(ForeignKey("usuarios.id"), nullable=False)
    retirado_por_persona_id: Mapped[int] = mapped_column(ForeignKey("personal.id"), nullable=False)
    entregado_en: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))

    def __repr__(self):
        return f"<Entrega(id={self.id}, entregado_por={self.entregado_por}, retirado_por_persona_id={self.retirado_por_persona_id})>"