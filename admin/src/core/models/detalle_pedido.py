from src.core.database import Base
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import ForeignKey, UniqueConstraint

class DetallePedido(Base):
    """Modelo para representar los detalles de un pedido."""
    __tablename__ = "detalle_pedidos"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    pedido_id: Mapped[int] = mapped_column(ForeignKey("pedidos.id"), nullable=False)
    persona_id: Mapped[int] = mapped_column(ForeignKey("personal.id"), nullable=False)
    tipo_comida: Mapped[str] = mapped_column(nullable=False)
    tipo_menu_id: Mapped[int] = mapped_column(ForeignKey("tipos_menu.id"), nullable=False)
    condicion: Mapped[str] = mapped_column(nullable=False)
    autorizado: Mapped[bool] = mapped_column(nullable=False, default=False)

    persona: Mapped["Personal"] = relationship(lazy="joined")
    __table_args__ = (
        UniqueConstraint("pedido_id", "persona_id", "tipo_comida", name="uq_detalle_pedido_persona_comida"),
    )

    def __repr__(self):
        return f"<DetallePedido(id={self.id}, pedido_id={self.pedido_id}, persona_id={self.persona_id}, tipo_comida={self.tipo_comida}, condicion={self.condicion}, autorizado={self.autorizado})>"