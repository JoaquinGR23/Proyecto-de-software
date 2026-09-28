from src.core.database import Base
from sqlalchemy.orm import Mapped, mapped_column

class Roles(Base):
    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    nombre: Mapped[str] = mapped_column(nullable=False)

    def __repr__(self):
        return f"<Roles(id={self.id}, nombre={self.nombre})>"