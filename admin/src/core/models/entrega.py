from src.core.database import Base
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import ForeignKey, DateTime
from datetime import datetime, timezone

class Entrega(Base):
    """Modelo para representar las entregas de pedidos."""
    __tablename__ = "entregas"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    # Quién entrega en el servidor (Usuario logueado del Sector Comedor)
    entregado_por: Mapped[int] = mapped_column(ForeignKey("usuarios.id"), nullable=False)
    # Persona física del hospital que vino a retirar todo el grupo de comidas
    responsable_id: Mapped[int] = mapped_column(ForeignKey("personal.id"), nullable=False)
    # Registro de auditoría temporal automático
    entregado_en: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))

    def __repr__(self):
        return f"<Entrega(id={self.id}, entregado_por={self.entregado_por}, responsable_id={self.responsable_id})>"
