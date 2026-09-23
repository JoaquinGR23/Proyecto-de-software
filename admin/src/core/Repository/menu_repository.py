from src.core.database import db
from src.core.models.tipo_menu import TipoMenu

def crear_tipo_menu(tipo: TipoMenu) -> TipoMenu:
    db.session.add(tipo)
    db.session.commit()
    return tipo

def listar_tipos_menu():
    return db.session.query(TipoMenu).all()

def obtener_tipo_menu_por_nombre(nombre: str) -> TipoMenu | None:
    return db.session.query(TipoMenu).filter_by(nombre=nombre).first()

def actualizar_tipo_menu(id: int, **campos) -> TipoMenu | None:
    tipo = db.session.query(TipoMenu).get(id)
    if tipo is None:
        return None
    
    for campo, valor in campos.items():
        setattr(tipo, campo, valor)
        
    db.session.commit()
    return tipo