from src.core.database import Base
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime, timezone
from sqlalchemy import DateTime
from sqlalchemy import ForeignKey

class Usuarios(Base):
    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(unique=True, nullable=False)
    nombre: Mapped[str] = mapped_column(nullable=False)
    apellido: Mapped[str] = mapped_column(nullable=False)
    contrasena_hash: Mapped[str] = mapped_column(nullable=False)
    activo: Mapped[bool] = mapped_column(nullable=False)
    rol_id: Mapped[int] = mapped_column(ForeignKey("roles.id"), nullable=False)
    sector_id: Mapped[int] = mapped_column (ForeignKey("sectores.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=lambda:datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(
            DateTime, 
            default=lambda: datetime.now(timezone.utc),
            onupdate=lambda: datetime.now(timezone.utc),
    )
    
    def __repr__(self):
        return f"<Usuarios(id={self.id}, email={self.email}, nombre={self.nombre}, apellido={self.apellido}, activo={self.activo}, rol_id={self.rol_id}, sector_id={self.sector_id})>"