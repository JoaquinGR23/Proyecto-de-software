from src.core.database import Base
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import UniqueConstraint


class Permiso(Base):
    __tablename__ = "permisos"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    modulo: Mapped[str] = mapped_column(nullable=False)
    accion: Mapped[str] = mapped_column(nullable=False)

    __table_args__ = (
        UniqueConstraint("modulo", "accion", name="uq_permiso_modulo_accion"),
    )