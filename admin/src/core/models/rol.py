from src.core.database import Base
from sqlalchemy.orm import Mapped, mapped_column,relationship

class Roles(Base):
    """Modelo para representar los roles de usuario en el sistema."""
    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    nombre: Mapped[str] = mapped_column(nullable=False)
    usuarios: Mapped[list["Usuarios"]] = relationship(back_populates="rol")
    permisos: Mapped[list["Permiso"]] = relationship(
        secondary="roles_permisos", back_populates="roles"
    )
    def __repr__(self):
        return f"<Roles(id={self.id}, nombre={self.nombre})>"