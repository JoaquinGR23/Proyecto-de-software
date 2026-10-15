from datetime import datetime, timezone
from typing import TYPE_CHECKING, Optional
from sqlalchemy import DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.core.database import Base

if TYPE_CHECKING:
    from src.core.models.rol import Roles
    from src.core.models.sectores import Sectores

class Usuarios(Base):
    """Modelo para representar a los usuarios del sistema."""
    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(unique=True, nullable=False)
    nombre: Mapped[str] = mapped_column(nullable=False)
    apellido: Mapped[str] = mapped_column(nullable=False)
    dni: Mapped[str] = mapped_column(nullable=False)
    contrasena_hash: Mapped[str] = mapped_column(nullable=False)
    activo: Mapped[bool] = mapped_column(nullable=False)
    rol_id: Mapped[int] = mapped_column(ForeignKey("roles.id"), nullable=False)
    rol: Mapped["Roles"] = relationship(back_populates="usuarios")
    sector_id: Mapped[int | None] = mapped_column(ForeignKey("sectores.id"), nullable=True)
    sector: Mapped["Sectores"] = relationship(back_populates="usuarios")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=lambda:datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(
            DateTime, 
            default=lambda: datetime.now(timezone.utc),
            onupdate=lambda: datetime.now(timezone.utc),
    )
    
    def __repr__(self):
        return f"<Usuarios(id={self.id}, email={self.email}, nombre={self.nombre}, apellido={self.apellido}, activo={self.activo}, rol_id={self.rol_id}, sector_id={self.sector_id})>"