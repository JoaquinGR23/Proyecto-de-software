from src.core.models.detalle_pedido import DetallePedido
from src.core.database import Base
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import ForeignKey

class DetalleEntrega(Base):
    """Modelo para representar los detalles de entrega."""
    __tablename__ = "detalle_entregas"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    entrega_id: Mapped[int] = mapped_column(ForeignKey("entregas.id"), nullable=False)
    detalle_pedido_id: Mapped[int] = mapped_column(ForeignKey("detalle_pedidos.id"), unique=True, nullable=False)

    detalle_pedido: Mapped["DetallePedido"] = relationship(lazy="joined")
    
    def __repr__(self):
        return f"<DetalleEntrega(id={self.id}, entrega_id={self.entrega_id}, detalle_pedido_id={self.detalle_pedido_id})>"