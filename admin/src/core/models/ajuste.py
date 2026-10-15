from src.core.database import Base
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime, timezone
from sqlalchemy import DateTime, CheckConstraint


class Ajustes(Base):
    """Modelo para representar los ajustes del sistema."""
    __tablename__ = "ajustes"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    items_por_pagina: Mapped[int] = mapped_column(nullable=False, default=25)
    sitio_deshabilitado: Mapped[bool] = mapped_column(nullable=False, default=False)
    mensaje_mantenimiento: Mapped[str] = mapped_column(default="El sitio se encuentra en mantenimiento. Por favor, vuelva más tarde.")
    updated_at: Mapped[datetime] = mapped_column(
            DateTime,
            default=lambda: datetime.now(timezone.utc),
            onupdate=lambda: datetime.now(timezone.utc),
    )

    __table_args__ = (
        CheckConstraint("id = 1", name="ck_ajustes_single_row"),
    )

    def __repr__(self):
        return f"<Ajustes(id={self.id}, items_por_pagina={self.items_por_pagina}, sitio_deshabilitado={self.sitio_deshabilitado})>"