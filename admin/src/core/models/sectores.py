from src.core.database import Base
from sqlalchemy.orm import Mapped, mapped_column,relationship
from datetime import datetime, timezone
from sqlalchemy import DateTime

class Sectores(Base):
    __tablename__ = "sectores"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    nombre: Mapped[str] = mapped_column(nullable=False)
    descripcion: Mapped[str] = mapped_column(nullable=False)
    activo: Mapped[bool] = mapped_column(nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
    usuarios: Mapped[list["Usuarios"]] = relationship(back_populates="sector")
    def __repr__(self):
        return f"<Sectores(id={self.id}, nombre={self.nombre}, activo={self.activo})>"