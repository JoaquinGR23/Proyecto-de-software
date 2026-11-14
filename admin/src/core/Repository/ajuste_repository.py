from src.core.database import db
from src.core.models.ajuste import Ajustes

CAMPOS_PERMITIDOS = {
    "items_por_pagina",
    "sitio_deshabilitado",
    "mensaje_mantenimiento",
    "desayuno_inicio",
    "desayuno_fin",
    "almuerzo_inicio",
    "almuerzo_fin",
    "merienda_inicio",
    "merienda_fin",
    "cena_inicio",
    "cena_fin",
    "horario_corte",
}


def obtener_ajustes() -> Ajustes | None:
    """Obtener los ajustes de la base de datos (fila única id=1)."""
    return db.session.query(Ajustes).filter_by(id=1).first()


def actualizar_ajustes(**campos) -> Ajustes | None:
    """Actualizar los ajustes de la base de datos."""
    ajustes = obtener_ajustes()
    if ajustes is None:
        return None

    campos_filtrados = {k: v for k, v in campos.items() if k in CAMPOS_PERMITIDOS}

    for campo, valor in campos_filtrados.items():
        setattr(ajustes, campo, valor)

    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return ajustes