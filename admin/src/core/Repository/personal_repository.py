from src.core.database import db
from src.core.models.personal import Personal
from sqlalchemy import or_
from src.core.models.tipo_personal import TipoPersonal


def crear_personal(persona: Personal) -> Personal:
    db.session.add(persona)
    db.session.commit()
    return persona

def listar_personal(filtros=None):
    query = db.session.query(Personal)

    if filtros:
        # 1. Filtrar por DNI (coincidencia parcial o exacta)
        if filtros.get('dni'):
            query = query.filter(Personal.dni.ilike(f"%{filtros['dni']}%"))

        # 2. Filtrar por Nombre o Apellido
        if filtros.get('nombre'):
            termino = f"%{filtros['nombre']}%"
            query = query.filter(
                (Personal.nombre.ilike(termino)) | (Personal.apellido.ilike(termino))
            )

        # 3. Filtrar por Sector ID
        if filtros.get('sector'):
            query = query.filter(Personal.sector_id == filtros['sector'])

        # 4. Filtrar por Tipo de Personal ID
        if filtros.get('tipo_personal'):
            query = query.filter(Personal.tipo_personal_id == filtros['tipo_personal'])

        if filtros.get('tipo_menu'):
            query = query.filter(Personal.tipo_menu_id == filtros['tipo_menu'])

        # 5. Filtrar por Estado (Activo / Inactivo)
        if 'estado' in filtros and filtros['estado'] is not None:
            estado_bool = str(filtros['estado']).lower() in ['true', '1', 'si']
            query = query.filter(Personal.activo == estado_bool)

    return query.all()
    

def obtener_personal_por_dni(dni: str) -> Personal | None:
    return db.session.query(Personal).filter_by(dni=dni).first()

def actualizar_personal(id: int, **campos) -> Personal | None:
    persona = db.session.query(Personal).get(id)
    if persona is None:
        return None
    for campo, valor in campos.items():
        setattr(persona, campo, valor)
    db.session.commit()
    return persona

def obtener_personal_por_id(person_id: int):
    return db.session.query(Personal).get(person_id)

def buscar_personal_api(
    page: int = 1,
    per_page: int = 25,
    dni: str = None,
    query: str = None,
    sector_id: int = None,
    sector_restringido_jefe: int = None,
    staff_type_id: int = None,
    activo: bool = True, # Por defecto solo personas activas
):
    q = db.session.query(Personal)

    # Regla para Jefe de Servicio: Sector propio O Residente
    if sector_restringido_jefe is not None:
        q = q.join(Personal.tipo_personal).filter(
            or_(
                Personal.sector_id == sector_restringido_jefe,
                TipoPersonal.es_residente == True
            )
        )
    elif sector_id is not None:
        # Para roles sin restricción (Alimentación / Comedor)
        q = q.filter(Personal.sector_id == sector_id)

    # Filtro por DNI
    if dni:
        q = q.filter(Personal.dni.ilike(f"%{dni}%"))

    # Búsqueda por Nombre o Apellido
    if query:
        q = q.filter(
            or_(
                Personal.nombre.ilike(f"%{query}%"),
                Personal.apellido.ilike(f"%{query}%")
            )
        )

    # Filtro por Tipo de Personal
    if staff_type_id is not None:
        q = q.filter(Personal.tipo_personal_id == staff_type_id)

    # Filtro por Estado (por defecto True)
    if activo is not None:
        q = q.filter(Personal.activo == activo)

    # Paginador
    paginacion = q.paginate(page=page, per_page=per_page, error_out=False)
    return paginacion