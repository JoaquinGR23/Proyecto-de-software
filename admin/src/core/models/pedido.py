from src.core.database import Base
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import ForeignKey, DateTime, UniqueConstraint
from datetime import date, datetime, timezone

class Pedido(Base):
    """Modelo para representar los pedidos de comida por sector."""
    __tablename__ = "pedidos"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    sector_id: Mapped[int] = mapped_column(ForeignKey("sectores.id"), nullable=False)
    fecha: Mapped[date] = mapped_column(nullable=False)
    estado: Mapped[str] = mapped_column(nullable=False, default="confirmado")
    creado_por: Mapped[int] = mapped_column(ForeignKey("usuarios.id"), nullable=False)
    revisado_por: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"), nullable=True)
    revisado_en: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    motivo_rechazo: Mapped[str | None] = mapped_column(nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    __table_args__ = (
        UniqueConstraint("sector_id", "fecha", name="uq_pedido_sector_fecha"),
    )

    def __repr__(self):
        return f"<Pedido(id={self.id}, sector_id={self.sector_id}, fecha={self.fecha}, estado={self.estado})>"