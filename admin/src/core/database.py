from flask_sqlalchemy_lite import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase

db = SQLAlchemy()

def init_app(app):
    db.init_app(app)

    return db

def reset_db():
    from src.core.ajuste import Ajustes
    from src.core.roles import Roles
    from src.core.sectores import Sectores
    from src.core.usuarios import Usuarios
    

    print("Resetting database...")
    Base.metadata.drop_all(bind=db.engine)
    Base.metadata.create_all(bind=db.engine)
    print("Done")



class Base(DeclarativeBase):
    pass