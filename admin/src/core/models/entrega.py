from src.core.models.personal import Personal
from src.core.database import Base
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import ForeignKey, DateTime, String
from datetime import datetime, timezone, timedelta

from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from src.core.models.detalle_entrega import DetalleEntrega

def ahora_argentina():
    """Devuelve la fecha y hora actual en la zona horaria de Argentina (UTC-3)."""
    tz_arg = timezone(timedelta(hours=-3))
    return datetime.now(tz_arg).replace(tzinfo=None)
class Entrega(Base):
    """Modelo para representar las entregas de pedidos."""
    __tablename__ = "entregas"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    # Quién entrega en el servidor (Usuario logueado del Sector Comedor)
    entregado_por: Mapped[int] = mapped_column(ForeignKey("usuarios.id"), nullable=False)
    # Persona física del hospital que vino a retirar todo el grupo de comidas, que es personal del hospital (no necesariamente el mismo que entrega en el servidor)
    responsable_id: Mapped[int] = mapped_column(ForeignKey("personal.id"), nullable=True)
    #datos por si retira un tercero externo
    responsable_dni: Mapped[str | None] = mapped_column(String(20), nullable=True)
    responsable_nombre: Mapped[str | None] = mapped_column(String(100), nullable=True)
    responsable_apellido: Mapped[str | None] = mapped_column(String(100), nullable=True)
    # Registro de auditoría temporal automático
    entregado_en: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=ahora_argentina)
    # Relación con los detalles de entrega
    detalles_entrega: Mapped[list["DetalleEntrega"]] = relationship(lazy="joined")
    
    responsable: Mapped["Personal | None"] = relationship(lazy="joined")
    
    def __repr__(self):
        return f"<Entrega(id={self.id}, entregado_por={self.entregado_por}, responsable_id={self.responsable_id})>"
