from src.core.database import db
from src.core.models.ajuste import Ajustes

def obtener_ajustes() -> Ajustes | None:
    
    return db.session.query(Ajustes).first()

def actualizar_ajustes(**campos) -> Ajustes | None:
    ajustes = obtener_ajustes()
    if ajustes is None:
        return None
    
    for campo, valor in campos.items():
        if hasattr(ajustes, campo):
            setattr(ajustes, campo, valor)
            
    db.session.commit()

    return ajustes