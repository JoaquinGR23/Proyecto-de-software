from datetime import datetime, timezone
from typing import TYPE_CHECKING
from sqlalchemy import DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.core.database import Base

if TYPE_CHECKING:
    from src.core.models.usuarios import Usuarios
    
class Sectores(Base):
    """Sector o servicio del hospital."""

    __tablename__ = "sectores"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    nombre: Mapped[str] = mapped_column(nullable=False, unique=True)
    descripcion: Mapped[str] = mapped_column(nullable=False)
    activo: Mapped[bool] = mapped_column(nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
    # Para poder obtener las listas de usuarios de un sector determinado 
    usuarios: Mapped[list["Usuarios"]] = relationship(back_populates="sector")

    def __repr__(self):
        return f"<Sectores(id={self.id}, nombre={self.nombre}, activo={self.activo})>"