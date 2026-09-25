from src.core.database import Base
from sqlalchemy.orm import Mapped, mapped_column,relationship

class Roles(Base):
    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    nombre: Mapped[str] = mapped_column(nullable=False)
    usuarios: Mapped[list["Usuarios"]] = relationship(back_populates="rol")
    def __repr__(self):
        return f"<Roles(id={self.id}, nombre={self.nombre})>"