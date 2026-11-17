from flask_sqlalchemy_lite import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import text

db = SQLAlchemy()

def init_app(app):
    """Inicializa la extensión SQLAlchemy con la aplicación Flask."""
    db.init_app(app)

    return db

def reset_db():
    """Elimina todas las tablas de la base de datos y las vuelve a crear."""
    from src.core.models.ajuste import Ajustes
    from src.core.models.rol import Roles
    from src.core.models.sectores import Sectores
    from src.core.models.usuarios import Usuarios
    from src.core.models.tipo_menu import TipoMenu
    from src.core.models.tipo_personal import TipoPersonal
    from src.core.models.permiso import Permiso
    from src.core.models.rol_permiso import RolPermiso
    from src.core.models.personal import Personal
    from src.core.models.cupo import Cupo
    from src.core.models.pedido import Pedido
    from src.core.models.detalle_pedido import DetallePedido
    from src.core.models.entrega import Entrega
    from src.core.models.detalle_entrega import DetalleEntrega
    from src.core.models.historial_autorizacion import HistorialAutorizacion

    print("Resetting database...")
    Base.metadata.drop_all(bind=db.engine)
    Base.metadata.create_all(bind=db.engine)
    print("Done")

class Base(DeclarativeBase):
    """Clase base para los modelos de SQLAlchemy."""
    pass