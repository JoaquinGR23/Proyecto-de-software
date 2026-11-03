from sqlalchemy import func, select
from src.core.database import db
from src.core.models.detalle_pedido import DetallePedido
from src.core.models.personal import Personal
from src.core.models.tipo_menu import TipoMenu

def _confirmar() -> None:
    """Confirma la transacción; si falla, la deshace y vuelve a lanzar el error."""
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

def crear_tipo_menu(tipo: TipoMenu) -> TipoMenu:
    """ Crea un nuevo tipo de menú en la base de datos. """
    db.session.add(tipo)
    _confirmar()
    return tipo

def listar_tipos_menu():
    """Devuelve una lista de todos los tipos de menú en la base de datos."""
    return db.session.query(TipoMenu).all()

def obtener_tipo_menu_por_nombre(nombre: str) -> TipoMenu | None:
    """Obtiene un tipo de menú por su nombre."""
    return db.session.query(TipoMenu).filter_by(nombre=nombre).first()

def actualizar_tipo_menu(id: int, **campos) -> TipoMenu | None:
    """Actualiza un tipo de menú existente en la base de datos."""
    tipo = db.session.query(TipoMenu).get(id)
    if tipo is None:
        return None
    
    for campo, valor in campos.items():
        setattr(tipo, campo, valor)
        
    _confirmar()
    return tipo

# Parte opcional para operaciones CRUD
def obtener_tipo_menu_por_id(tipo_id: int) -> TipoMenu | None:
    """Devuelve un tipo de menú por su id, o None si no existe."""
    return db.session.get(TipoMenu, tipo_id)


def nombre_en_uso_por_otro(nombre: str, tipo_id: int | None = None) -> bool:
    """Indica si el nombre ya lo usa otro tipo de menú (sin distinguir mayúsculas)."""
    consulta = select(TipoMenu.id).where(func.lower(TipoMenu.nombre) == nombre.lower())
    if tipo_id is not None:
        consulta = consulta.where(TipoMenu.id != tipo_id)
    return db.session.scalar(consulta.limit(1)) is not None


def buscar_tipos_menu(nombre=None, pagina=1, por_pagina=10):
    """Busca tipos de menú por nombre, ordenados alfabéticamente y paginados.

    Devuelve (lista_de_tipos, total_de_resultados).
    """
    consulta = select(TipoMenu)
    if nombre:
        consulta = consulta.where(TipoMenu.nombre.ilike(f"%{nombre}%"))

    total = db.session.scalar(select(func.count()).select_from(consulta.subquery()))
    consulta = (
        consulta.order_by(TipoMenu.nombre)
        .limit(por_pagina)
        .offset((pagina - 1) * por_pagina)
    )
    return list(db.session.scalars(consulta)), total


def contar_personal_por_tipo() -> dict:
    """Devuelve {tipo_menu_id: cantidad de personal que lo tiene asignado}."""
    filas = db.session.execute(
        select(Personal.tipo_menu_id, func.count()).group_by(Personal.tipo_menu_id)
    ).all()
    return {tipo_id: cantidad for tipo_id, cantidad in filas}


def contar_usos(tipo_id: int) -> tuple[int, int]:
    """Devuelve (personal asignado, detalles de pedido) que usan el tipo de menú."""
    personal = db.session.scalar(
        select(func.count()).select_from(Personal).where(Personal.tipo_menu_id == tipo_id)
    )
    detalles = db.session.scalar(
        select(func.count()).select_from(DetallePedido).where(DetallePedido.tipo_menu_id == tipo_id)
    )
    return personal, detalles


def eliminar_tipo_menu(tipo: TipoMenu) -> None:
    """Elimina el tipo de menú y confirma el cambio."""
    db.session.delete(tipo)
    _confirmar()