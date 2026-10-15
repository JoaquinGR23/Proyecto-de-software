from src.core.models.sectores import Sectores
from src.core.database import Base
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import ForeignKey, DateTime, UniqueConstraint
from datetime import datetime, timezone

class Cupo(Base):
    """Modelo para representar los cupos de comida por sector."""
    __tablename__ = "cupos"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    sector_id: Mapped[int] = mapped_column(ForeignKey("sectores.id"), nullable=False)
    sector: Mapped["Sectores"] = relationship()
    tipo_comida: Mapped[str] = mapped_column(nullable=False)
    cantidad: Mapped[int] = mapped_column(nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    __table_args__ = (
        UniqueConstraint("sector_id", "tipo_comida", name="uq_cupo_sector_tipo_comida"),
    )

    def __repr__(self):
        return f"<Cupo(id={self.id}, sector_id={self.sector_id}, tipo_comida={self.tipo_comida}, cantidad={self.cantidad})>"