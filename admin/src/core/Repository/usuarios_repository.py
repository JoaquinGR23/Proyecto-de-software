from src.core.database import db
from src.core.models.usuarios import Usuarios
from src.core.bcrypt import bcrypt
from sqlalchemy import or_, desc, asc 

def crear_usuario(usuario: Usuarios) -> Usuarios:
    """Crea un nuevo usuario en la base de datos."""
    usuario.contrasena_hash = bcrypt.generate_password_hash(usuario.contrasena_hash.encode('utf-8')).decode('utf-8')
    db.session.add(usuario)
    db.session.commit()
    return usuario

def listar_usuarios_busqueda(filtros: dict, pagina_actual: int = 1, por_pagina: int = 5):
    """Lista usuarios según los filtros proporcionados, con paginación y ordenamiento."""
    # Iniciamos la consulta base
    query = db.session.query(Usuarios)
    
    # 1. Filtro por Correo Electrónico
    if filtros.get('email'):
        query = query.filter(Usuarios.email.ilike(f"%{filtros['email']}%"))
        
    # 2. Filtro por Nombre o Apellido (Combinado con OR)
    if filtros.get('nombre_apellido'):
        buscar = f"%{filtros['nombre_apellido']}%"
        query = query.filter(or_(Usuarios.nombre.ilike(buscar), Usuarios.apellido.ilike(buscar)))
        
    # 3. Filtro por DNI
    if filtros.get('dni'):
        query = query.filter(Usuarios.dni.ilike(f"%{filtros['dni']}%"))
        
    # 4. Filtro por Activo (Sí | No)
    if filtros.get('activo') in ['true', 'false']:
        estado_booleano = filtros['activo'] == 'true'
        query = query.filter(Usuarios.activo == estado_booleano)
        
    # 5. Filtro por Rol
    if filtros.get('rol_id'):
        query = query.filter(Usuarios.rol_id == int(filtros['rol_id']))
        
    # 6. Filtro por Sector o servicio
    if filtros.get('sector_id'):
        query = query.filter(Usuarios.sector_id == int(filtros['sector_id']))

    # 7. PROCESAR ORDENAMIENTO (Fecha creación, Apellido y Nombre, Email)
    sort_by = filtros.get('sort', 'fecha')  # Criterio por defecto
    order = filtros.get('order', 'desc')   # Sentido por defecto
    
    # Mapeamos los campos según el requerimiento
    if sort_by == 'apellido_nombre':
        # Ordena por apellido y luego por nombre
        columnas_orden = [Usuarios.apellido, Usuarios.nombre]
    elif sort_by == 'email':
        columnas_orden = [Usuarios.email]
    else:
        columnas_orden = [Usuarios.created_at] # Por defecto: Fecha de creación

    # Aplicamos el sentido ascendente o descendente a las columnas seleccionadas
    if order == 'desc':
        query = query.order_by(*[desc(col) for col in columnas_orden])
    else:
        query = query.order_by(*[asc(col) for col in columnas_orden])

    # 1. Contamos el total de usuarios que cumplen con los filtros (antes del corte)
    total_filtrados = query.count()
    
    # 2. Calculamos el offset (cuántos registros saltearse desde el inicio)
    offset_calculado = (pagina_actual - 1) * por_pagina
    
    # 3. Cortamos la consulta para traer solo los de la página actual
    usuarios_paginados = query.limit(por_pagina).offset(offset_calculado).all()
    
    # Devolvemos tanto la lista recortada como el total general
    return usuarios_paginados, total_filtrados


def existe_usuario(email: str) -> Usuarios | None:
    """Verifica si un usuario con el correo electrónico proporcionado ya existe en la base de datos."""
    return db.session.query(Usuarios).filter_by(email=email).first()


def obtener_usuario_por_id(id: int) -> Usuarios | None:
    """Devuelve un usuario por su ID, o None si no existe."""
    return db.session.query(Usuarios).get(id)


def email_en_uso_por_otro(email: str, usuario_id: int) -> bool:
    """Verifica si un correo electrónico ya está en uso por otro usuario distinto al proporcionado."""
    return db.session.query(Usuarios).filter(Usuarios.email == email, Usuarios.id != usuario_id).first() is not None


def editar_usuario(id: int, **campos) -> Usuarios | None:
    """Edita un usuario existente en la base de datos, permitiendo actualizar campos específicos."""
    usuario = db.session.query(Usuarios).get(id)
    if usuario is None:
        return None

    campos_editables = {"nombre", "apellido", "email", "dni", "rol_id", "sector_id"}

    for campo in campos_editables.intersection(campos):
        setattr(usuario, campo, campos[campo])

    if campos.get("contrasena"):
        usuario.contrasena_hash = bcrypt.generate_password_hash(campos["contrasena"].encode('utf-8')).decode('utf-8')

    db.session.commit()
    return usuario


def cambiar_estado_usuario(id: int, activo: bool) -> Usuarios | None:
    """Activa o bloquea un usuario. Devuelve None si no existe."""
    usuario = db.session.query(Usuarios).get(id)
    if usuario is None:
        return None

    usuario.activo = activo
    db.session.commit()
    return usuario


def eliminar_usuario(id: int) -> bool:
    """Elimina un usuario. Devuelve False si no existe.

    Si la base rechaza el borrado (por ejemplo, porque tiene registros
    asociados) deshace la operación y vuelve a lanzar el error para que
    lo maneje el service.
    """
    usuario = db.session.query(Usuarios).get(id)
    if usuario is None:
        return False

    try:
        db.session.delete(usuario)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return True


