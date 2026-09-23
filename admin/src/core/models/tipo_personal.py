from src.core.database import Base
from sqlalchemy.orm import Mapped, mapped_column


class TipoPersonal(Base):
    __tablename__ = "tipos_personal"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    nombre: Mapped[str] = mapped_column(nullable=False, unique=True)