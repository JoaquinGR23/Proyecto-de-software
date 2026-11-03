from sqlalchemy import func
from src.core.database import db
from src.core.models.personal import Personal
from sqlalchemy import or_, asc, desc
from sqlalchemy.orm import joinedload
from src.core.models.tipo_personal import TipoPersonal
from src.core.models.detalle_pedido import DetallePedido

def crear_personal(personal: Personal) -> Personal:
    """Crea un nuevo personal en la base de datos."""
    db.session.add(personal)
    db.session.commit()
    return personal

def guardar_varios_personal(lista_personal: list[Personal]):
    """Guarda varios registros de personal en la base de datos."""
    try:
        db.session.add_all(lista_personal)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        raise e

def actualizar_personal_existente(personal: Personal) -> Personal:
    """Actualiza un registro de personal existente en la base de datos."""
    db.session.commit()
    return personal

def eliminar_personal(personal: Personal):
    """Elimina un registro de personal de la base de datos."""
    db.session.delete(personal)
    db.session.commit()

def obtener_personal_por_id(person_id: int) -> Personal | None:
    """Obtiene un registro de personal por su ID, incluyendo sus relaciones con tipo_personal, sector y tipo_menu."""
    return db.session.query(Personal).options(
        joinedload(Personal.tipo_personal),
        joinedload(Personal.sector),
        joinedload(Personal.tipo_menu)
    ).filter(Personal.id == person_id).first()

def obtener_personal_por_dni(dni: str) -> Personal | None:
    """Obtiene un registro de personal por su DNI."""
    return db.session.query(Personal).filter(Personal.dni == str(dni).strip()).first()

def obtener_tipo_personal_por_id(tipo_id: int) -> TipoPersonal | None:
    """Obtiene un tipo de personal por su ID."""
    return db.session.get(TipoPersonal, tipo_id)

def persona_tiene_pedidos_o_entregas(person_id: int) -> bool:
    """Verifica si un registro de personal tiene pedidos o entregas asociados en la base de datos."""
    return db.session.query(
        db.session.query(DetallePedido).filter(DetallePedido.persona_id == person_id).exists()
    ).scalar()

def listar_personal_busqueda(
    pagina_actual: int = 1,
    por_pagina: int = 5,
    dni=None,
    nombre_o_apellido=None,
    sector_id=None,
    tipo_personal_id=None,
    activo=None,
    order_by="apellido_nombre",
    order_dir="asc",
    es_jefe_servicio: bool = False,
    fecha_consulta=None
):
    """Lista registros de personal con opciones de filtrado, ordenamiento y paginación."""
    query = db.session.query(Personal).options(
        joinedload(Personal.tipo_personal),
        joinedload(Personal.sector),
        joinedload(Personal.tipo_menu),
    )

    if dni:
        query = query.filter(Personal.dni.ilike(f"%{dni.strip()}%"))

    if nombre_o_apellido:
        termino = f"%{nombre_o_apellido.strip()}%"
        query = query.filter(
            or_(
                Personal.nombre.ilike(termino),
                Personal.apellido.ilike(termino)
            )
        )

    if es_jefe_servicio:
        query = query.outerjoin(Personal.tipo_personal)
        
        condicion_residente = func.lower(TipoPersonal.nombre).in_(['residente', 'residentes'])
        
        if sector_id:
            # Si tiene sector: trae el personal de su sector O residentes
            query = query.filter(
                or_(
                    Personal.sector_id == sector_id,
                    condicion_residente
                )
            )
        else:
            # Si NO tiene sector: trae ÚNICAMENTE residentes
            query = query.filter(condicion_residente)

    # Caso Administrador u otro rol con filtro por sector
    elif sector_id:
        query = query.filter(Personal.sector_id == sector_id)

    if tipo_personal_id:
        query = query.filter(Personal.tipo_personal_id == tipo_personal_id)

    if activo is not None:
        query = query.filter(Personal.activo == activo)

    if fecha_consulta is not None:
        query = query.filter(func.date(Personal.created_at) <= fecha_consulta)

    total = query.count()

    direccion = asc if order_dir == "asc" else desc

    if order_by == "dni":
        query = query.order_by(direccion(Personal.dni))
    elif order_by == "fecha_creacion":
        query = query.order_by(direccion(Personal.created_at))
    else:
        if order_dir == "asc":
            query = query.order_by(asc(Personal.apellido), asc(Personal.nombre))
        else:
            query = query.order_by(desc(Personal.apellido), desc(Personal.nombre))

    offset_calculado = (pagina_actual - 1) * por_pagina
    items = query.limit(por_pagina).offset(offset_calculado).all()

    return items, total

def listar_dnis() -> set[str]:
    """Devuelve el conjunto de DNI de todo el personal registrado."""
    return {str(dni).strip() for (dni,) in db.session.query(Personal.dni).all()}