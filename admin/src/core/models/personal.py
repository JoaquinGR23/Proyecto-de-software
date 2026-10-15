from src.core.database import Base
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import ForeignKey, DateTime
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from src.core.models.tipo_personal import TipoPersonal
    from src.core.models.sectores import Sectores
    from src.core.models.tipo_menu import TipoMenu

class Personal(Base):
    """Modelo para representar al personal que realiza pedidos de comida."""
    __tablename__ = "personal"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    dni: Mapped[str] = mapped_column(unique=True, nullable=False)
    nombre: Mapped[str] = mapped_column(nullable=False)
    apellido: Mapped[str] = mapped_column(nullable=False)
    tipo_personal_id: Mapped[int] = mapped_column(ForeignKey("tipos_personal.id"), nullable=False)
    sector_id: Mapped[int | None] = mapped_column(ForeignKey("sectores.id"), nullable=True)
    tipo_menu_id: Mapped[int] = mapped_column(ForeignKey("tipos_menu.id"), nullable=False)
    activo: Mapped[bool] = mapped_column(nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    tipo_personal: Mapped["TipoPersonal"] = relationship("TipoPersonal")
    sector: Mapped[Optional["Sectores"]] = relationship("Sectores")
    tipo_menu: Mapped["TipoMenu"] = relationship("TipoMenu")

    def __repr__(self):
        return f"<Personal(id={self.id}, dni={self.dni}, nombre={self.nombre}, apellido={self.apellido}, activo={self.activo})>"