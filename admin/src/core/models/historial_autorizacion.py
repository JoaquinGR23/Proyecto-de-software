from datetime import datetime, timezone
from sqlalchemy import ForeignKey, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.core.database import Base
from src.core.models.usuarios import Usuarios
from src.core.models.detalle_pedido import DetallePedido


class HistorialAutorizacion(Base):
    """Registra cambios posteriores sobre el estado autorizado de cada detalle de pedido."""
    __tablename__ = "historial_autorizacion"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    detalle_pedido_id: Mapped[int] = mapped_column(ForeignKey("detalle_pedidos.id"), nullable=False)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"), nullable=False)
    fecha_modificacion: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    estado_previo: Mapped[bool] = mapped_column(nullable=False)

    detalle: Mapped["DetallePedido"] = relationship()
    usuario: Mapped["Usuarios"] = relationship()

    def __repr__(self):
        return (
            f"<HistorialAutorizacion(id={self.id}, detalle_pedido_id={self.detalle_pedido_id}, "
            f"usuario_id={self.usuario_id}, estado_previo={self.estado_previo})>"
        )