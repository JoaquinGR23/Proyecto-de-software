from flask import Blueprint, jsonify, request, session
from src.core.database import db
from src.core.models.usuarios import Usuarios
from src.core.Repository.usuarios_repository import crear_usuario, listar_usuarios_busqueda, actualizar_usuario
from src.core.services.login_service import autenticar_usuario
from src.core.Repository.ajuste_repository import obtener_ajustes
from src.core.Repository.roles_repository import rol_tiene_permiso

#token 
import jwt
import datetime
from functools import wraps
from flask import current_app 

#pedidos
import math
from datetime import date
from sqlalchemy.exc import IntegrityError
from src.core.models.pedido import Pedido
from src.core.models.detalle_pedido import DetallePedido
from src.core.models.enums import TipoComida, Condicion, EstadoPedido
from src.core.Repository.usuarios_repository import obtener_usuario_por_id
from src.core.Repository.personal_repository import obtener_personal_por_id
from src.core.Repository.cupo_repository import obtener_cupo
from src.core.Repository.pedido_repository import obtener_pedido, crear_pedido_con_detalles, obtener_pedido_por_id,reemplazar_detalles_de_pedido,eliminar_pedido_con_detalles,listar_pedidos_filtrados,totales_de_pedidos
from src.core.Repository.detalle_pedido_repository import listar_detalles_de_pedido, listar_detalles_con_persona
from src.core.services.pedido_service import armar_filas_pedido
from src.core.services.cupo_service import (
    crear_cupo as service_crear_cupo,
    editar_cupo as service_editar_cupo,
    listar_cupos as service_listar_cupos,
    ErrorDetalle,
)
from src.core.Repository.sectores_repository import obtener_sector_por_id
from src.core.models.sectores import Sectores

#entrega
from src.core.services import entrega_service

SECRET_KEY = "clave_secreta_hospital_grupo16"  # Cambiar a una clave más segura en producción

api_bp = Blueprint('api', __name__, url_prefix='/api/v1')

def token_requerido(f):
    @wraps(f)
    def decorada(*args, **kwargs):
        token = None
        if 'Authorization' in request.headers:
            auth_header = request.headers['Authorization']
            try:
                # Se queda solo con la cadena del token después de "Bearer "
                token = auth_header.split(" ")[1]
            except IndexError:
                return jsonify({"status": "error", "message": "Formato inválido. Debe ser Bearer <token>"}), 401

        if not token:
            return jsonify({"status": "error", "message": "Falta el token de acceso"}), 401

        try:
            datos = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
            request.usuario_actual = datos
        except jwt.ExpiredSignatureError:
            return jsonify({"status": "error", "message": "El token ha expirado"}), 401
        except jwt.InvalidTokenError:
            return jsonify({"status": "error", "message": "Token inválido"}), 401

        return f(*args, **kwargs)
    return decorada

def api_permission_required(modulo: str, accion: str):
    """Decorador para endpoints de API: chequea permiso en BD y devuelve 403 JSON."""
    def decorator(f):
        @wraps(f)
        def decorada(*args, **kwargs):
            from src.core.Repository.roles_repository import rol_tiene_permiso
            
            # Buscamos los datos reales inyectados por tu validador de JWT en la petición
            if not hasattr(request, "usuario_actual") or request.usuario_actual is None:
                return jsonify({"status": "error", "message": "Falta token de autenticación obligatorio"}), 401
            
            # Extraemos el 'rol_id' real que viene dentro del Token (en tu token figura como 'rol_id': 4)
            rol_id = request.usuario_actual.get("rol_id")
            if not rol_id:
                return jsonify({"status": "error", "message": "Rol no identificado en el token"}), 403
                
            # Validamos contra la base de datos usando el rol_id del JWT
            if not rol_tiene_permiso(rol_id, modulo, accion):
                return jsonify({"status": "error", "message": f"Sin permiso {accion} en módulo {modulo}"}), 403
                
            return f(*args, **kwargs)
        return decorada
    return decorator

@api_bp.route('/status')
def status():
    return jsonify({"status": "ok", "message": "API de Gestión de Comidas activa"})

#region - AUTH - Endpoints
#Iniciar sesión y obtener token JWT
@api_bp.route('/auth/login', methods=['POST'])
def api_login():
    datos = request.get_json() or {}
    email = datos.get("email")
    password = datos.get("password")
    
    user = autenticar_usuario(email, password)
    if user is None:
        return jsonify({"status": "error", "message": "Usuario o contraseña incorrectos"}), 401
    
    # La API no usa session. Genera un Token JWT y lo devuelve
    token = jwt.encode({
        "user_id": user.id,
        "email": user.email,
        "rol": user.rol.nombre,
        "rol_id": user.rol_id,
        "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=2)
    }, SECRET_KEY, algorithm="HS256")
    
    return jsonify({
        "status": "success",
        "message": "Autenticación exitosa",
        "token": token
    }), 200

#Cerrar sesion
@api_bp.route('/auth/logout', methods=['POST'])
@token_requerido
def api_logout():
    return jsonify({
        "status": "success", 
        "message": f"Cierre de sesión exitoso para el usuario {request.usuario_actual['email']}."
    }), 200

#Obtener información del usuario autenticado
@api_bp.route('/auth/me', methods=['GET'])
@token_requerido
def api_me():
    usuario = obtener_usuario_por_id(request.usuario_actual["user_id"])
    if usuario is None or not usuario.activo:
        return jsonify({"status": "error", "message": "Usuario inexistente o bloqueado"}), 401

    return jsonify({
        "id": usuario.id,
        "nombre": usuario.nombre,
        "apellido": usuario.apellido,
        "email": usuario.email,
        "rol": usuario.rol.nombre,
        "sector": {"id": usuario.sector.id, "nombre": usuario.sector.nombre} if usuario.sector else None,
    }), 200

#endregion - AUTH - Endpoints
#region - USUARIOS - Endpoints
#Endpointer de prueba para cambiar el rol de un usuario (solo Admin puede hacerlo)
@api_bp.route('/usuarios/cambiar-rol', methods=['POST'])
@token_requerido
@api_permission_required('usuarios', 'editarRol')
def api_cambiar_rol():
    if request.usuario_actual["rol"] != "Administrador":
        return jsonify({"status": "error", "message": "No tienes permisos de administrador"}), 403

    datos = request.get_json() or {}
    user_id = datos.get("user_id", 1)       # Por defecto el usuario 1
    nuevo_rol_id = datos.get("rol_id", 2)   # Por defecto le ponemos el rol 2
    
    usuario = actualizar_usuario(user_id, rol_id=nuevo_rol_id)
    if usuario:
        return jsonify({
            "status": "success",
            "message": f"Rol del usuario: {usuario.nombre} actualizado a {nuevo_rol_id} con éxito."
        }), 200
    return jsonify({"status": "error", "message": "Usuario no encontrado"}), 404

#Listado de usuarios 
@api_bp.route('/usuarios', methods=['GET'])
@token_requerido
@api_permission_required('usuarios', 'listar')
def listar_usuarios_api():
    # 1. Validamos usando el nombre exacto de tu seed
    if request.usuario_actual["rol"] != "Administrador":
        return jsonify({"status": "error", "message": "No tienes permisos de administrador"}), 403

    # 2. Desempaquetamos la tupla (Ignoramos el conteo total usando _)
    usuarios_paginados, _ = listar_usuarios_busqueda({})
    
    # 3. Recorremos los objetos Usuarios puros que están adentro de usuarios_paginados
    resultado = []
    for u in usuarios_paginados:
        resultado.append({
            "id": u.id,
            "email": u.email,
            "nombre_completo": f"{u.nombre} {u.apellido}",
            "rol_id": u.rol_id
        })

    return jsonify(resultado), 200

#Agregar un usuario nuevo (solo prueba)
@api_bp.route('/usuarios', methods=['POST'])    
@token_requerido 
@api_permission_required('usuarios', 'crear')
def api_crear_usuario():
    if request.usuario_actual["rol"] != "Administrador":
        return jsonify({"status": "error", "message": "No tienes permisos de administrador"}), 403
    
    datos = request.get_json() or {}
    
    nombre = datos.get("nombre", "Usuario")
    apellido = datos.get("apellido", "API")
    email = datos.get("email", "nuevo.api@example.com")
    contrasena= datos.get("contrasena", "123456")
    dni = datos.get("dni", "00000000")
    rol_id = datos.get("rol_id", 1)
    sector_id = datos.get("sector_id", 1)

    nuevo = crear_usuario(Usuarios(nombre=nombre, apellido=apellido, email=email, contrasena_hash=contrasena, dni=dni, rol_id=rol_id, sector_id=sector_id, activo=True))    
    return jsonify({
        "status": "success",
        "message": f"Usuario {nuevo.nombre} creado con éxito desde la API.",
        "id": nuevo.id
    }), 201

#endregion - USUARIOS - Endpoints
#region - Requests de PEDIDOS
#Crear un pedido nuevo 
@api_bp.route('/requests', methods=['POST'])
@token_requerido
@api_permission_required('pedidos', 'crear')
def api_crear_pedido():
    usuario = obtener_usuario_por_id(request.usuario_actual["user_id"])
    if usuario is None or usuario.sector_id is None:
        return jsonify({"status": "error", "message": "Ud. debe tener un sector asignado para realizar pedidos"}), 400

    datos = request.get_json() or {}

    try:
        fecha = date.fromisoformat(datos.get("fecha") or "")
    except ValueError:
        return jsonify({"status": "error", "message": "La fecha es obligatoria con formato AAAA-MM-DD"}), 400

    comidas = datos.get("comidas")
    if not comidas:
        return jsonify({"status": "error", "message": "Falta el detalle de comidas"}), 400

    if obtener_pedido(usuario.sector_id, fecha):
        return jsonify({"status": "error", "message": "Ya existe un pedido de su sector para esa fecha"}), 409

    filas, mensaje = armar_filas_pedido(comidas, usuario)
    if mensaje:
        return jsonify({"status": "error", "message": mensaje}), 400

    pedido = Pedido(
        sector_id=usuario.sector_id,
        fecha=fecha,
        estado=EstadoPedido.confirmado.value,
        creado_por=usuario.id,
    )
    try:
        crear_pedido_con_detalles(pedido, filas)
    except IntegrityError:
        return jsonify({"status": "error", "message": "Ya existe un pedido de su sector para esa fecha"}), 409

    return jsonify({
        "status": "success",
        "message": "Pedido creado con éxito",
        "id": pedido.id,
        "fecha": fecha.isoformat(),
        "estado": pedido.estado,
        "total_detalles": len(filas)
    }), 201

#Obtener un pedido en especifico
@api_bp.route('/requests/<int:request_id>', methods=['GET'])
@token_requerido
@api_permission_required('pedidos', 'ver')
def api_obtener_pedido(request_id):
    usuario = obtener_usuario_por_id(request.usuario_actual["user_id"])

    pedido = obtener_pedido_por_id(request_id)
    if pedido is None:
        return jsonify({"status": "error", "message": "El pedido no existe"}), 404
    if pedido.sector_id != usuario.sector_id:
        return jsonify({"status": "error", "message": "El pedido no pertenece a su sector"}), 403

    comidas = {}                 # personas por comida (lo pedido)
    totales_pedidos = {}         # cantidad por comida y tipo de menú
    totales_autorizados = {}     # lo mismo, solo lo autorizado

    for d, persona in listar_detalles_con_persona(pedido.id):
        comidas.setdefault(d.tipo_comida, []).append({
            "persona_id": persona.id,
            "nombre": persona.nombre,
            "apellido": persona.apellido,
            "dni": persona.dni,
            "tipo_menu_id": d.tipo_menu_id,
            "condicion": d.condicion,
        })

        menu = str(d.tipo_menu_id)
        por_menu = totales_pedidos.setdefault(d.tipo_comida, {})
        por_menu[menu] = por_menu.get(menu, 0) + 1

        if d.autorizado:
            por_menu_aut = totales_autorizados.setdefault(d.tipo_comida, {})
            por_menu_aut[menu] = por_menu_aut.get(menu, 0) + 1

    respuesta = {
        "id": pedido.id,
        "fecha": pedido.fecha.isoformat(),
        "estado": pedido.estado,
        "comidas": comidas,
        "totales_pedidos": totales_pedidos,
    }

    # Solo si Alimentación ya lo revisó, se agrega lo autorizado (aparte, sin mezclar)
    if pedido.estado != EstadoPedido.confirmado.value:
        respuesta["totales_autorizados"] = totales_autorizados

    return jsonify(respuesta), 200

#Editar un pedido existente (solo si está pendiente de revisión)    
@api_bp.route('/requests/<int:request_id>', methods=['PUT'])
@token_requerido
@api_permission_required('pedidos', 'editar')
def api_modificar_pedido(request_id):
    usuario = obtener_usuario_por_id(request.usuario_actual["user_id"])

    pedido = obtener_pedido_por_id(request_id)
    
    if pedido is None:
        return jsonify({"status": "error", "message": "El pedido no existe"}), 404
    if pedido.sector_id != usuario.sector_id:
        return jsonify({"status": "error", "message": "El pedido no pertenece a tu sector"}), 403
    if pedido.estado != EstadoPedido.confirmado.value:
        return jsonify({"status": "error", "message": "Solo se puede modificar un pedido pendiente de revisión"}), 409

    datos = request.get_json() or {}
    comidas = datos.get("comidas")
    if not comidas:
        return jsonify({"status": "error", "message": "Falta el detalle de comidas"}), 400
    nueva_fecha = pedido.fecha
    
    if datos.get("fecha"):
        try:
            nueva_fecha = date.fromisoformat(datos["fecha"])
        except (ValueError, TypeError):
            return jsonify({"status": "error", "message": "La fecha debe tener formato AAAA-MM-DD"}), 400

        existente = obtener_pedido(usuario.sector_id, nueva_fecha)
        if existente and existente.id != pedido.id:
            return jsonify({"status": "error", "message": "Ya existe un pedido de su sector para esa fecha"}), 409
    filas, mensaje = armar_filas_pedido(comidas, usuario)
    if mensaje:
        return jsonify({"status": "error", "message": mensaje}), 400
    pedido.fecha = nueva_fecha
    reemplazar_detalles_de_pedido(pedido, filas)

    return jsonify({
        "status": "success",
        "message": "Pedido modificado con éxito",
        "id": pedido.id,
        "fecha": pedido.fecha.isoformat(),
        "estado": pedido.estado,
        "total_detalles": len(filas)
    }), 200

#Eliminar un pedido existente 
@api_bp.route('/requests/<int:request_id>', methods=['DELETE'])
@token_requerido
@api_permission_required('pedidos', 'eliminar')
def api_eliminar_pedido(request_id):
    usuario = obtener_usuario_por_id(request.usuario_actual["user_id"])

    pedido = obtener_pedido_por_id(request_id)
    if pedido is None:
        return jsonify({"status": "error", "message": "El pedido no existe"}), 404
    if pedido.sector_id != usuario.sector_id:
        return jsonify({"status": "error", "message": "El pedido no pertenece a su sector"}), 403
    if pedido.estado != EstadoPedido.confirmado.value:
        return jsonify({"status": "error", "message": "Solo se puede eliminar un pedido pendiente de revisión"}), 409

    eliminar_pedido_con_detalles(pedido)
    return "", 204

#Listar pedidos con filtros y paginación
@api_bp.route('/requests', methods=['GET'])
@token_requerido
@api_permission_required('pedidos', 'ver')
def api_listar_pedidos():
    usuario = obtener_usuario_por_id(request.usuario_actual["user_id"])
    if usuario is None or usuario.sector_id is None:
        return jsonify({"status": "error", "message": "Ud. debe tener un sector asignado para consultar pedidos"}), 400

    filtros = {}
    try:
        if request.args.get("fecha_desde"):
            filtros["fecha_desde"] = date.fromisoformat(request.args["fecha_desde"])
        if request.args.get("fecha_hasta"):
            filtros["fecha_hasta"] = date.fromisoformat(request.args["fecha_hasta"])
    except ValueError:
        return jsonify({"status": "error", "message": "Las fechas deben tener formato AAAA-MM-DD"}), 400

    tipo_comida = request.args.get("tipo_comida")
    if tipo_comida:
        if tipo_comida not in {t.value for t in TipoComida}:
            return jsonify({"status": "error", "message": f"Tipo de comida inválido: {tipo_comida}"}), 400
        filtros["tipo_comida"] = tipo_comida

    estado = request.args.get("estado")
    if estado:
        if estado not in {e.value for e in EstadoPedido}:
            return jsonify({"status": "error", "message": f"Estado inválido: {estado}"}), 400
        filtros["estado"] = estado

    tipo_menu_id = request.args.get("tipo_menu_id", type=int)
    if tipo_menu_id:
        filtros["tipo_menu_id"] = tipo_menu_id

    pagina = max(request.args.get("page", 1, type=int), 1)
    ajustes = obtener_ajustes()
    por_pagina = ajustes.items_por_pagina if ajustes else 25

    pedidos, total = listar_pedidos_filtrados(usuario.sector_id, filtros, pagina, por_pagina)

    # {pedido_id: {comida: {menu: cantidad}}}
    totales = {}
    for pedido_id, comida, menu, cantidad in totales_de_pedidos([p.id for p in pedidos], filtros):
        totales.setdefault(pedido_id, {}).setdefault(comida, {})[str(menu)] = cantidad

    return jsonify({
        "data": [{
            "id": p.id,
            "fecha": p.fecha.isoformat(),
            "estado": p.estado,
            "totales_pedidos": totales.get(p.id, {})
        } for p in pedidos],
        "pagination": {
            "page": pagina,
            "per_page": por_pagina,
            "total": total,
            "total_pages": math.ceil(total / por_pagina) if total else 1
        }
    }), 200

#endregion - Requests de PEDIDOS

#region - QUOTAS (CUPOS) ENDPOINTS
def _serializar_cupo(cupo):
    return {
        "id": cupo.id,
        "sector_id": cupo.sector_id,
        "sector_nombre": cupo.sector.nombre if cupo.sector else None,
        "tipo_comida": cupo.tipo_comida,
        "cantidad": cupo.cantidad,
        "created_at": cupo.created_at.isoformat() if cupo.created_at else None,
        "updated_at": cupo.updated_at.isoformat() if cupo.updated_at else None,
    }
def _aplicar_filtro_sector(filtros: dict, usuario_actual: dict) -> dict:
    """Aplica filtro de sector según rol. Jefe de Servicio: solo su sector (o lista vacía si no tiene)."""
    rol = usuario_actual.get("rol")
    if rol == "Jefe de Servicio":
        sector_id = usuario_actual.get("sector_id")
        if sector_id is None:
            # Sin sector asignado: lista vacía (no devuelve todos)
            filtros["sector_id"] = -1
        else:
            filtros["sector_id"] = sector_id
    # Servicio de Alimentación y Administrador: ven todos (sin filtro extra)
    # Sector Comedor: ve todos (solo lectura)
    return filtros

@api_bp.route('/quotas', methods=['GET'])
@token_requerido
@api_permission_required('cupos', 'ver')
def listar_quotas():
    """Listado de cupos con filtros y paginación."""
    # Query params
    sector_id = request.args.get('sector_id', type=int)
    tipo_comida = request.args.get('tipo_comida', type=str)
    page = request.args.get('page', 1, type=int)
    sort = request.args.get('sort', 'sector', type=str)
    order = request.args.get('order', 'asc', type=str)

    if page < 1:
        page = 1

    filtros = {}
    if sector_id:
        filtros['sector_id'] = sector_id
    if tipo_comida:
        if tipo_comida not in {t.value for t in TipoComida}:
            return jsonify({"status": "error", "message": f"Tipo de comida inválido: {tipo_comida}"}), 400
        filtros['tipo_comida'] = tipo_comida
    filtros['sort'] = sort
    filtros['order'] = order

    # Aplicar filtro por rol
    filtros = _aplicar_filtro_sector(filtros, request.usuario_actual)

    cupos, total, pagina_actual, total_paginas = service_listar_cupos(filtros, page)

    resultado = [_serializar_cupo(c) for c in cupos]

    return jsonify({
        "data": resultado,
        "pagination": {
            "page": pagina_actual,
            "per_page": len(resultado),
            "total": total,
            "total_pages": total_paginas
        }
    }), 200

@api_bp.route('/quotas/<int:cupo_id>', methods=['GET'])
@token_requerido
@api_permission_required('cupos', 'ver')
def obtener_quota(cupo_id):
    """Detalle de un cupo por ID."""
    from src.core.Repository.cupo_repository import obtener_cupo_por_id
    cupo = obtener_cupo_por_id(cupo_id)
    if cupo is None:
        return jsonify({"status": "error", "message": "Cupo no encontrado"}), 404

    # Jefe de Servicio: solo su sector
    if request.usuario_actual.get("rol") == "Jefe de Servicio":
        sector_id = request.usuario_actual.get("sector_id")
        if sector_id is None or cupo.sector_id != sector_id:
            return jsonify({"status": "error", "message": "No tiene permiso para ver este cupo"}), 403

    return jsonify({"data": _serializar_cupo(cupo)}), 200

@api_bp.route('/quotas', methods=['POST'])
@token_requerido
@api_permission_required('cupos', 'crear')
def crear_quota():
    """Crear un nuevo cupo."""
    datos = request.get_json() or {}

    # Validaciones básicas de campos requeridos
    for campo in ("sector_id", "tipo_comida", "cantidad"):
        if campo not in datos:
            return jsonify({"status": "error", "message": f"Campo requerido: {campo}"}), 400

    # Validar tipo_comida
    tipo_comida = str(datos.get("tipo_comida", "")).strip()
    if tipo_comida not in {t.value for t in TipoComida}:
        return jsonify({"status": "error", "message": f"Tipo de comida inválido: {tipo_comida}"}), 400

    # Validar sector existe y está activo
    try:
        sector_id = int(datos.get("sector_id"))
    except (TypeError, ValueError):
        return jsonify({"status": "error", "message": "sector_id debe ser un entero"}), 400

    sector = obtener_sector_por_id(sector_id)
    if sector is None:
        return jsonify({"status": "error", "message": "El sector no existe"}), 404
    if not sector.activo:
        return jsonify({"status": "error", "message": "No se puede crear cupo en sector inactivo"}), 400

    # Validar cantidad
    try:
        cantidad = int(datos.get("cantidad"))
    except (TypeError, ValueError):
        return jsonify({"status": "error", "message": "cantidad debe ser un entero"}), 400
    if cantidad <= 0:
        return jsonify({"status": "error", "message": "La cantidad debe ser mayor a cero"}), 400

    cupo_creado, errores = service_crear_cupo(datos)

    if errores:
        # Detectar error de unicidad -> 409
        if any(e.codigo == "unicidad" for e in errores):
            return jsonify({"status": "error", "message": errores[0].mensaje}), 409
        return jsonify({"status": "error", "message": errores[0].mensaje}), 400

    return jsonify({"data": _serializar_cupo(cupo_creado)}), 201

@api_bp.route('/quotas/<int:cupo_id>', methods=['PUT'])
@token_requerido
@api_permission_required('cupos', 'editar')
def actualizar_quota(cupo_id):
    """Actualizar un cupo existente."""
    from src.core.Repository.cupo_repository import obtener_cupo_por_id

    cupo = obtener_cupo_por_id(cupo_id)
    if cupo is None:
        return jsonify({"status": "error", "message": "Cupo no encontrado"}), 404

    # Jefe de Servicio: no puede editar
    if request.usuario_actual.get("rol") == "Jefe de Servicio":
        return jsonify({"status": "error", "message": "No tiene permiso para editar cupos"}), 403

    datos = request.get_json() or {}
    if not datos:
        return jsonify({"status": "error", "message": "Sin datos para actualizar"}), 400

    # Validar tipo_comida si viene
    if "tipo_comida" in datos:
        tipo_comida = str(datos.get("tipo_comida", "")).strip()
        if tipo_comida not in {t.value for t in TipoComida}:
            return jsonify({"status": "error", "message": f"Tipo de comida inválido: {tipo_comida}"}), 400

    # Validar sector si viene
    if "sector_id" in datos:
        try:
            sector_id = int(datos.get("sector_id"))
        except (TypeError, ValueError):
            return jsonify({"status": "error", "message": "sector_id debe ser un entero"}), 400
        sector = obtener_sector_por_id(sector_id)
        if sector is None:
            return jsonify({"status": "error", "message": "El sector no existe"}), 404
        if not sector.activo:
            return jsonify({"status": "error", "message": "No se puede asignar cupo a sector inactivo"}), 400

    # Validar cantidad si viene
    if "cantidad" in datos:
        try:
            cantidad = int(datos.get("cantidad"))
        except (TypeError, ValueError):
            return jsonify({"status": "error", "message": "cantidad debe ser un entero"}), 400
        if cantidad <= 0:
            return jsonify({"status": "error", "message": "La cantidad debe ser mayor a cero"}), 400

    cupo_actualizado, errores = service_editar_cupo(cupo_id, datos)

    if errores:
        if any(e.codigo == "unicidad" for e in errores):
            return jsonify({"status": "error", "message": errores[0].mensaje}), 409
        if any(e.codigo == "no_encontrado" for e in errores):
            return jsonify({"status": "error", "message": errores[0].mensaje}), 404
        return jsonify({"status": "error", "message": errores[0].mensaje}), 400

    return jsonify({"data": _serializar_cupo(cupo_actualizado)}), 200

#entregas
#Listar entregas (todas, filtradas por fecha, o tipo de menu)
@api_bp.route('/deliveries', methods=['GET'])
@token_requerido
@api_permission_required('entregas', 'ver')
def get_deliveries():
    filtros = request.args
    entregas = entrega_service.listar_entregas_service(filtros)
    
    resultado = [{
        "id": e.id,
        "responsable_id": e.responsable_id,
        "entregado_en": e.entregado_en.isoformat()
    } for e in entregas]
    return jsonify(resultado), 200

#Registrar una entrega
@api_bp.route('/deliveries', methods=['POST'])
@token_requerido
@api_permission_required('entregas', 'crear')
def post_delivery():
    data = request.get_json()
    usuario_actual_id = session.get("user_id", 1) # Fallback a 1 para pruebas locales
    
    try:
        nueva_entrega = entrega_service.registrar_entrega_multiple(data, usuario_actual_id)
        return jsonify({
            "mensaje": "Entrega registrada exitosamente",
            "delivery_id": nueva_entrega.id
        }), 201
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except KeyError as e:
        return jsonify({"error": str(e)}), 409

#Detalle de una entrega específica
@api_bp.route('/deliveries/<int:delivery_id>', methods=['GET'])
@token_requerido
@api_permission_required('entregas', 'detalle')
def get_delivery_detail(delivery_id):
    entrega = entrega_service.obtener_detalle_entrega(delivery_id)
    if not entrega:
        return jsonify({"error": "Entrega no encontrada"}), 404
        
    return jsonify({
        "id": entrega.id,
        "entregado_por": entrega.entregado_por,
        "responsable_id": entrega.responsable_id,
        "entregado_en": entrega.entregado_en.isoformat()
    }), 200

#Resumen de entregas
@api_bp.route('/deliveries/summary', methods=['GET'])
@token_requerido
@api_permission_required('entregas', 'resumen')
def get_delivery_summary():
    filtros = request.args
    resumen = entrega_service.obtener_resumen_service(filtros)
    return jsonify(resumen), 200


#endregion - QUOTAS (CUPOS) ENDPOINTS
#region - CONFIGURATION ENDPOINT
@api_bp.route('/configuration', methods=['GET'])
def get_configuration():
    ajustes = obtener_ajustes()
    if ajustes is None:
        return jsonify({
            "items_por_pagina": 25,
            "sitio_deshabilitado": False,
            "mensaje_mantenimiento": "El sitio se encuentra en mantenimiento. Por favor, vuelva más tarde."
        }), 200

    return jsonify({
        "items_por_pagina": ajustes.items_por_pagina,
        "sitio_deshabilitado": ajustes.sitio_deshabilitado,
        "mensaje_mantenimiento": ajustes.mensaje_mantenimiento
    }), 200
#endregion -
#region - Swagger Spec
@api_bp.route('/swagger.json')
def swagger_spec():
    # Este mapa le dice a Swagger qué botones dibujar
    return jsonify({
        "openapi": "3.0.0",
        "info": {
            "title": "API Hospital - Gestión de Comidas",
            "version": "1.0.0",
            "description": "Documentación interactiva de los métodos de la API."
        },
        "servers": [
            {
                "url": "/", 
                "description": "Servidor actual (Local o Producción)"
            }
        ],
        "components": {
            "securitySchemes": {
                "BearerAuth": {
                    "type": "http",
                    "scheme": "bearer",
                    "bearerFormat": "JWT"
                }
            }
        },
        "security": [
            {"BearerAuth": []}
        ]
        ,
        "paths": {
            "/api/v1/status": {
                "get": {
                    "summary": "Verificar estado de la API",
                    "responses": {"200": {"description": "API Activa"}}
                }
            },
            "/api/v1/usuarios": {
                "get": {
                    "summary": "Obtener la lista de todos los usuarios",
                    "responses": {"200": {"description": "Lista de usuarios en JSON"}}
                },
                "post": {
                    "summary": "Crear un nuevo usuario en el sistema",
                    "requestBody": {
                        "required": True,
                        "content": { 
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                   "properties": {
                                        "nombre": {"type": "string", "example": "Juan"},
                                        "apellido": {"type": "string", "example": "Pérez"},
                                        "email": {"type": "string", "example": "juan@example.com"},
                                        "contrasena": {"type": "string", "example": "123456"},
                                        "dni": {"type": "string", "example": "12345678"},
                                        "rol_id": {"type": "integer", "example": 1},
                                        "sector_id": {"type": "integer", "example": 1}
                                    },
                                    "required": ["nombre", "apellido", "email", "contrasena", "dni", "rol_id", "sector_id"]
                                }
                            }
                        }
                    },
                    "responses": {"201": {"description": "Usuario creado exitosamente"}}
                }
            },
            "/api/v1/usuarios/cambiar-rol": {
                "post": {
                    "summary": "Cambiar el rol de un usuario",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "user_id": {"type": "integer", "example": 1},
                                        "rol_id": {"type": "integer", "example": 2}
                                    },
                                    "required": ["user_id", "rol_id"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {"description": "Rol actualizado con éxito"},
                        "404": {"description": "Usuario no encontrado"}
                    }
                }
            },
            "/api/v1/auth/login": {
                "post": {
                    "summary": "Iniciar sesión de un usuario y obtener un token JWT",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "email": {"type": "string", "example": "usuario@example.com"},
                                        "password": {"type": "string", "example": "123456"}
                                    },
                                    "required": ["email", "password"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {"description": "Autenticación exitosa"},
                        "401": {"description": "Usuario o contraseña incorrectos"}
                    }
                }
            },
            "/api/v1/auth/logout": {
                "post": {
                    "summary": "Cerrar sesión de un usuario",
                    "responses": {"200": {"description": "Cierre de sesión exitoso"}}
                }
            },
            "/api/v1/requests": {
                "get": {
                    "summary": "Listar los pedidos del sector del usuario (Jefe de Servicio)",
                    "description": "El sector se toma del usuario autenticado. Devuelve los pedidos paginados con sus totales por comida y tipo de menú. Si se filtra por comida o menú, los totales respetan el filtro.",
                    "parameters": [
                        {"name": "fecha_desde", "in": "query", "schema": {"type": "string", "format": "date"}, "description": "Fecha mínima (AAAA-MM-DD)"},
                        {"name": "fecha_hasta", "in": "query", "schema": {"type": "string", "format": "date"}, "description": "Fecha máxima (AAAA-MM-DD)"},
                        {"name": "tipo_comida", "in": "query", "schema": {"type": "string", "enum": ["desayuno", "almuerzo", "merienda", "cena"]}, "description": "Filtrar por tipo de comida"},
                        {"name": "tipo_menu_id", "in": "query", "schema": {"type": "integer"}, "description": "Filtrar por tipo de menú"},
                        {"name": "estado", "in": "query", "schema": {"type": "string", "enum": ["confirmado", "autorizado", "rechazado"]}, "description": "Filtrar por estado del pedido"},
                        {"name": "page", "in": "query", "schema": {"type": "integer", "default": 1}, "description": "Número de página"}
                    ],
                    "responses": {
                        "200": {"description": "Listado paginado de pedidos con sus totales"},
                        "400": {"description": "Filtro inválido (fecha, tipo de comida o estado) o usuario sin sector"},
                        "401": {"description": "Falta el token o es inválido"},
                        "403": {"description": "Sin permiso pedidos.ver"}
                    }
                },
                "post": {
                    "summary": "Crear un pedido de comidas (Jefe de Servicio)",
                    "description": "El sector se toma del usuario autenticado. Las personas que exceden el cupo quedan como Excepción.",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "fecha": {"type": "string", "format": "date", "example": "2026-10-10"},
                                        "comidas": {
                                            "type": "object",
                                            "description": "Ids de personas por tipo de comida",
                                            "additionalProperties": {
                                                "type": "array",
                                                "items": {"type": "integer"}
                                            },
                                            "example": {"almuerzo": [1, 3], "cena": [1]}
                                        }
                                    },
                                    "required": ["fecha", "comidas"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "201": {"description": "Pedido creado"},
                        "400": {"description": "Datos inválidos o persona inactiva / de otro sector"},
                        "401": {"description": "Falta el token o es inválido"},
                        "403": {"description": "El usuario no es Jefe de Servicio"},
                        "409": {"description": "Ya existe un pedido del sector para esa fecha"}
                    }
                }
            },
            "/api/v1/requests/{request_id}": {
                "get": {
                    "summary": "Obtener el detalle de un pedido (Jefe de Servicio, solo de su sector)",
                    "parameters": [
                        {"name": "request_id", "in": "path", "required": True, "schema": {"type": "integer", "example": 1}}
                    ],
                    "responses": {
                        "200": {"description": "Detalle del pedido"},
                        "401": {"description": "Falta el token o es inválido"},
                        "403": {"description": "No es Jefe de Servicio o el pedido es de otro sector"},
                        "404": {"description": "El pedido no existe"}
                    }
                },
                "put": {
                    "summary": "Modificar un pedido pendiente (Jefe de Servicio, solo de su sector)",
                    "parameters": [
                        {"name": "request_id", "in": "path", "required": True, "schema": {"type": "integer", "example": 1}}
                    ],
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "fecha": {"type": "string", "format": "date", "example": "2026-10-10"},
                                        "comidas": {
                                            "type": "object",
                                            "additionalProperties": {"type": "array", "items": {"type": "integer"}},
                                            "example": {"almuerzo": [1, 3], "cena": [1]}
                                        }
                                    },
                                    "required": ["comidas"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {"description": "Pedido modificado"},
                        "400": {"description": "Datos inválidos"},
                        "401": {"description": "Falta el token o es inválido"},
                        "403": {"description": "No es Jefe de Servicio o el pedido es de otro sector"},
                        "404": {"description": "El pedido no existe"},
                        "409": {"description": "El pedido ya fue autorizado o rechazado"}
                    }
                },
                "delete": {
                    "summary": "Eliminar un pedido pendiente (Jefe de Servicio, solo de su sector)",
                    "parameters": [
                        {"name": "request_id", "in": "path", "required": True, "schema": {"type": "integer", "example": 1}}
                    ],
                    "responses": {
                        "204": {"description": "Pedido eliminado"},
                        "401": {"description": "Falta el token o es inválido"},
                        "403": {"description": "Sin permiso o el pedido es de otro sector"},
                        "404": {"description": "El pedido no existe"},
                        "409": {"description": "El pedido ya fue autorizado o rechazado"}
                    }
                }
            },
            "/api/v1/auth/me": {
                "get": {
                    "summary": "Obtener los datos del usuario autenticado",
                    "responses": {
                        "200": {"description": "Datos del usuario (id, nombre, apellido, email, rol, sector)"},
                        "401": {"description": "Falta el token, es inválido o expiró"}
                    }
                }
            },
            "/api/v1/quotas": {
                "get": {
                    "summary": "Listar cupos con filtros y paginación",
                    "description": "Filtros: sector_id, tipo_comida, page, sort (sector|fecha), order (asc|desc). Jefe de Servicio ve solo su sector.",
                    "parameters": [
                        {"name": "sector_id", "in": "query", "schema": {"type": "integer"}, "description": "Filtrar por sector"},
                        {"name": "tipo_comida", "in": "query", "schema": {"type": "string", "enum": ["desayuno", "almuerzo", "merienda", "cena"]}, "description": "Filtrar por tipo de comida"},
                        {"name": "page", "in": "query", "schema": {"type": "integer", "default": 1}, "description": "Página"},
                        {"name": "sort", "in": "query", "schema": {"type": "string", "enum": ["sector", "fecha"], "default": "sector"}, "description": "Campo de ordenamiento"},
                        {"name": "order", "in": "query", "schema": {"type": "string", "enum": ["asc", "desc"], "default": "asc"}, "description": "Sentido"}
                    ],
                    "responses": {
                        "200": {"description": "Lista de cupos con paginación"},
                        "401": {"description": "Falta token o inválido"},
                        "403": {"description": "Sin permiso cupos.ver"}
                    }
                },
                "post": {
                    "summary": "Crear un nuevo cupo",
                    "description": "Requiere permiso cupos.crear (Administrador, Servicio de Alimentación). Valida sector activo, tipo_comida válido, cantidad > 0, unicidad sector+tipo.",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "sector_id": {"type": "integer", "example": 1},
                                        "tipo_comida": {"type": "string", "enum": ["desayuno", "almuerzo", "merienda", "cena"], "example": "almuerzo"},
                                        "cantidad": {"type": "integer", "example": 50, "minimum": 1}
                                    },
                                    "required": ["sector_id", "tipo_comida", "cantidad"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "201": {"description": "Cupo creado"},
                        "400": {"description": "Datos inválidos (campo faltante, tipo_comida inválido, cantidad <= 0, sector inexistente/inactivo)"},
                        "401": {"description": "Falta token o inválido"},
                        "403": {"description": "Sin permiso cupos.crear"},
                        "404": {"description": "Sector no existe"},
                        "409": {"description": "Ya existe cupo para ese sector y tipo de comida"}
                    }
                }
            },
            "/api/v1/quotas/{id}": {
                "get": {
                    "summary": "Obtener un cupo por ID",
                    "parameters": [
                        {"name": "id", "in": "path", "required": True, "schema": {"type": "integer"}}
                    ],
                    "responses": {
                        "200": {"description": "Detalle del cupo"},
                        "401": {"description": "Falta token o inválido"},
                        "403": {"description": "Sin permiso cupos.ver o Jefe de Servicio accede a sector ajeno"},
                        "404": {"description": "Cupo no encontrado"}
                    }
                },
                "put": {
                    "summary": "Actualizar un cupo",
                    "description": "Requiere permiso cupos.editar (Administrador, Servicio de Alimentación). Jefe de Servicio no puede editar.",
                    "parameters": [
                        {"name": "id", "in": "path", "required": True, "schema": {"type": "integer"}}
                    ],
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "sector_id": {"type": "integer", "example": 1},
                                        "tipo_comida": {"type": "string", "enum": ["desayuno", "almuerzo", "merienda", "cena"], "example": "almuerzo"},
                                        "cantidad": {"type": "integer", "example": 50, "minimum": 1}
                                    }
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {"description": "Cupo actualizado"},
                        "400": {"description": "Datos inválidos"},
                        "401": {"description": "Falta token o inválido"},
                        "403": {"description": "Sin permiso cupos.editar o Jefe de Servicio"},
                        "404": {"description": "Cupo o sector no encontrado"},
                        "409": {"description": "Unicidad violada (sector+tipo_comida ya existe)"}
                    }
                }
            },
            "/api/v1/deliveries": {
                "get": {
                    "summary": "Listar entregas",
                    "security": [{"BearerAuth": []}],
                    "description": "Retorna el listado de entregas. Accesible por Sector Comedor y Servicio de Alimentación.",
                    "parameters": [
                        {"name": "fecha", "in": "query", "required": False, "schema": {"type": "string", "format": "date"}, "description": "Filtrar por fecha (YYYY-MM-DD)"},
                        {"name": "tipo_comida", "in": "query", "required": False, "schema": {"type": "string", "enum": ["desayuno", "almuerzo", "merienda", "cena"]}},
                        {"name": "page", "in": "query", "required": False, "schema": {"type": "integer", "default": 1}, "description": "Número de página"},
                        {"name": "per_page", "in": "query", "required": False, "schema": {"type": "integer", "default": 10}, "description": "Elementos por página"}
                    ],
                    "responses": {
                        "200": {
                            "description": "Lista de entregas obtenida correctamente",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "array",
                                        "items": {
                                            "type": "object",
                                            "properties": {
                                                "id": {"type": "integer"},
                                                "responsable_id": {"type": "integer"},
                                                "entregado_en": {"type": "string", "format": "date-time"},
                                                "comidas_incluidas": {
                                                    "type": "array",
                                                    "items": {
                                                        "type": "object",
                                                        "properties": {
                                                            "persona_id": {"type": "integer"},
                                                            "tipo_comida": {"type": "string"}
                                                        }
                                                    }
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                },
                "post": {
                    "summary": "Registrar una nueva entrega",
                    "description": "Permite registrar el retiro de comida de una o varias personas en una sola operación. Exclusivo para Sector Comedor.",
                    "security": [{"BearerAuth": []}],
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "required": ["person_ids", "tipo_comida", "responsable_id"],
                                    "properties": {
                                        "person_ids": {
                                            "type": "array",
                                            "items": {"type": "integer"},
                                            "example": [1, 2, 3],
                                            "description": "Lista de IDs de las personas incluidas en el retiro"
                                        },
                                        "tipo_comida": {"type": "string", "enum": ["desayuno", "almuerzo", "merienda", "cena"], "example": "almuerzo"},
                                        "responsable_id": {"type": "integer", "example": 10, "description": "ID de la persona (Personal) que retira físicamente"}
                                    }
                                }
                            }
                        }
                    },
                    "responses": {
                        "201": {
                            "description": "Entrega registrada con éxito",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "delivery_id": {"type": "integer"},
                                            "mensaje": {"type": "string"}
                                        }
                                    }
                                }
                            }
                        },
                        "400": {"description": "Alguna persona no tiene autorización vigente para esa comida y fecha"},
                        "401": {"description": "Falta token o sesión inválida"},
                        "409": {"description": "Alguna persona ya tiene esa comida entregada el día de hoy"}
                    }
                }
            },
            "/api/v1/deliveries/{delivery_id}": {
                "get": {
                    "summary": "Obtener el detalle de una entrega",
                    "description": "Retorna el detalle completo de una entrega específica por su ID. Accesible por Sector Comedor y Servicio de Alimentación.",
                    "security": [{"BearerAuth": []}],
                    "parameters": [
                        {"name": "delivery_id", "in": "path", "required": True, "schema": {"type": "integer"}}
                    ],
                    "responses": {
                        "200": {
                            "description": "Detalle de la entrega obtenido",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "id": {"type": "integer"},
                                            "entregado_por": {"type": "integer"},
                                            "responsable_id": {"type": "integer"},
                                            "entregado_en": {"type": "string", "format": "date-time"},
                                            "detalles_pedido_vinculados": {
                                                "type": "array",
                                                "items": {"type": "integer"},
                                                "description": "Lista de IDs de detalle_pedidos consumidos"
                                            }
                                        }
                                    }
                                }
                            }
                        },
                        "401": {"description": "No autorizado"},
                        "404": {"description": "Entrega no encontrada"}
                    }
                }
            },
            "/api/v1/deliveries/summary": {
                "get": {
                    "summary": "Obtener el resumen de entregas",
                    "security": [{"BearerAuth": []}],
                    "description": "Muestra totales autorizados vs entregados por comida y menú. Accesible por Sector Comedor y Servicio de Alimentación.",
                    "parameters": [
                        {"name": "fecha", "in": "query", "required": False, "schema": {"type": "string", "format": "date"}, "description": "Fecha del resumen (Por defecto hoy)"},
                        {"name": "tipo_comida", "in": "query", "required": False, "schema": {"type": "string", "enum": ["desayuno", "almuerzo", "merienda", "cena"]}},
                        {"name": "sector", "in": "query", "required": False, "schema": {"type": "string"}, "description": "Filtrar opcionalmente por sector"}
                    ],
                    "responses": {
                        "200": {
                            "description": "Resumen calculado con éxito",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "fecha": {"type": "string"},
                                            "tipo_comida": {"type": "string"},
                                            "autorizados": {"type": "integer"},
                                            "entregados": {"type": "integer"}
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }

        }
    })
#endregion - Swagger Spec
