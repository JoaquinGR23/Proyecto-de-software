from sqlalchemy import func
from src.core.database import db
from src.core.models.cupo import Cupo
from src.core.models.pedido import Pedido
from src.core.models.personal import Personal
from src.core.models.sectores import Sectores
from src.core.models.usuarios import Usuarios


def _guardar():
    """Confirma la transacción; si falla, la revierte y relanza el error."""
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise


def crear_sector(sector: Sectores) -> Sectores:
    """Persiste un sector nuevo."""
    db.session.add(sector)
    _guardar()
    return sector


def listar_sectores():
    """Devuelve todos los sectores ordenados por nombre."""
    return db.session.query(Sectores).order_by(Sectores.nombre).all()


def obtener_sector_por_id(id: int) -> Sectores | None:
    """Busca un sector por su id."""
    return db.session.get(Sectores, id)


def obtener_sector_por_nombre(nombre: str) -> Sectores | None:
    """Busca un sector por nombre, sin distinguir mayúsculas."""
    return (
        db.session.query(Sectores)
        .filter(func.lower(Sectores.nombre) == nombre.strip().lower())
        .first()
    )


def nombre_en_uso_por_otro(nombre: str, sector_id: int | None = None) -> bool:
    """Indica si otro sector (distinto de sector_id) ya usa ese nombre."""
    query = db.session.query(Sectores.id).filter(
        func.lower(Sectores.nombre) == nombre.strip().lower()
    )
    if sector_id is not None:
        query = query.filter(Sectores.id != sector_id)
    return query.first() is not None


def actualizar_sector(id: int, **campos) -> Sectores | None:
    """Actualiza los campos indicados de un sector."""
    sector = obtener_sector_por_id(id)
    if sector is None:
        return None
    for campo, valor in campos.items():
        setattr(sector, campo, valor)
    _guardar()
    return sector


def contar_asociaciones(sector_id: int) -> dict[str, int]:
    """Cuenta los registros que dependen del sector."""
    def contar(modelo):
        return db.session.query(modelo).filter_by(sector_id=sector_id).count()

    return {
        "usuarios": contar(Usuarios),
        "personal": contar(Personal),
        "pedidos": contar(Pedido),
        "cupos": contar(Cupo),
    }


def contar_usuarios_activos(sector_id: int) -> int:
    """Cuenta los usuarios activos asociados al sector."""
    return db.session.query(Usuarios).filter_by(sector_id=sector_id, activo=True).count()


def eliminar_sector(sector: Sectores) -> None:
    """Elimina físicamente un sector."""
    db.session.delete(sector)
    _guardar()