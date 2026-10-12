from flask_sqlalchemy_lite import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import text

db = SQLAlchemy()

def init_app(app):
    db.init_app(app)

    return db

def reset_db():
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

    print("Limpiando base de datos con CASCADE...")
    
    # Executamos un borrado forzado del esquema para limpiar restricciones fantasmas
    with db.engine.connect() as connection:
        transaction = connection.begin()
        try:
            # Esto elimina el esquema público y lo recrea vacío, borrando CUALQUIER tabla colgada
            connection.execute(text("DROP SCHEMA public CASCADE;"))
            connection.execute(text("CREATE SCHEMA public;"))
            connection.execute(text("GRANT ALL ON SCHEMA public TO public;"))
            transaction.commit()
            print("Esquema purgado con éxito.")
        except Exception as e:
            transaction.rollback()
            print(f"Error al purgar el esquema: {e}")
            raise e

    # Ahora que todo está en cero absoluto, creamos las tablas limpias
    print("Creando nuevas tablas mapeadas...")
    Base.metadata.create_all(bind=db.engine)



class Base(DeclarativeBase):
    pass