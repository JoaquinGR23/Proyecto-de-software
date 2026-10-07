from flask import Blueprint, jsonify, request
from requests import post  
from src.core.database import db
from src.core.models.usuarios import Usuarios
from src.core.Repository.usuarios_repository import (
    crear_usuario,  
    listar_usuarios_busqueda,
    actualizar_usuario
)
from src.core.services.login_service import autenticar_usuario
from src.core.Repository.ajuste_repository import obtener_ajustes

#token 
import jwt
import datetime
from functools import wraps
from flask import current_app 

#pedidos
from datetime import date
from sqlalchemy.exc import IntegrityError
from src.core.models.pedido import Pedido
from src.core.models.detalle_pedido import DetallePedido
from src.core.models.enums import TipoComida, Condicion, EstadoPedido
from src.core.Repository.usuarios_repository import obtener_usuario_por_id
from src.core.Repository.pedido_repository import obtener_pedido, crear_pedido_con_detalles
from src.core.Repository.personal_repository import obtener_personal_por_id
from src.core.Repository.cupo_repository import obtener_cupo

TIPO_PERSONAL_FIJO = 2   # id de "Personal Fijo" en tipos_personal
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

@api_bp.route('/status')
def status():
    return jsonify({"status": "ok", "message": "API de Gestión de Comidas activa"})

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
        "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=2)
    }, SECRET_KEY, algorithm="HS256")
    
    return jsonify({
        "status": "success",
        "message": "Autenticación exitosa",
        "token": token
    }), 200

@api_bp.route('/auth/logout', methods=['POST'])
@token_requerido
def api_logout():
    return jsonify({
        "status": "success", 
        "message": f"Cierre de sesión exitoso para el usuario {request.usuario_actual['email']}."
    }), 200


@api_bp.route('/usuarios/cambiar-rol', methods=['POST'])
@token_requerido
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

@api_bp.route('/usuarios', methods=['GET'])
@token_requerido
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


@api_bp.route('/usuarios', methods=['POST'])    
@token_requerido 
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
#---------------------
#Requests de PEDIDOS
#---------------------
@api_bp.route('/requests', methods=['POST'])
@token_requerido
def api_crear_pedido():
    if request.usuario_actual["rol"] != "Jefe de Servicio":
        return jsonify({"status": "error", "message": "Ud. no posee permisos para crear pedidos"}), 403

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
        return jsonify({"status": "error", "message": "Ya existe un pedido de tu sector para esa fecha"}), 409

    tipos_validos = [t.value for t in TipoComida]
    detalle = []   # lista de (persona, tipo_comida, condicion)

    for tipo_comida, ids in comidas.items():
        if tipo_comida not in tipos_validos:
            return jsonify({"status": "error", "message": f"Tipo de comida inválido: {tipo_comida}"}), 400
        if not isinstance(ids, list) or len(set(ids)) != len(ids):
            return jsonify({"status": "error", "message": f"La lista de {tipo_comida} es inválida o tiene personas repetidas"}), 400

        cupo = obtener_cupo(usuario.sector_id, tipo_comida)
        cantidad_cupo = cupo.cantidad if cupo else 0

        for posicion, persona_id in enumerate(ids):
            persona = obtener_personal_por_id(persona_id)
            if persona is None:
                return jsonify({"status": "error", "message": f"La persona {persona_id} no existe"}), 400
            if not persona.activo:
                return jsonify({"status": "error", "message": f"La persona {persona.nombre+' '+ persona.apellido} está inactiva"}), 400
            if persona.tipo_personal_id == TIPO_PERSONAL_FIJO and persona.sector_id != usuario.sector_id:
                return jsonify({"status": "error", "message": f"El empleado {persona.nombre+' '+ persona.apellido} no pertenece a tu sector"}), 400

            condicion = Condicion.regular.value if posicion < cantidad_cupo else Condicion.excepcion.value
            detalle.append((persona, tipo_comida, condicion))

    pedido = Pedido(
        sector_id=usuario.sector_id,
        fecha=fecha,
        estado=EstadoPedido.confirmado.value,
        creado_por=usuario.id,
    )
    filas = [
        DetallePedido(
            persona_id=p.id,
            tipo_comida=c,
            tipo_menu_id=p.tipo_menu_id,
            condicion=cond,
            autorizado=False,
        )
        for p, c, cond in detalle
    ]

    try:
        crear_pedido_con_detalles(pedido, filas)
    except IntegrityError:
        return jsonify({"status": "error", "message": "Ya existe un pedido de tu sector para esa fecha"}), 409

    return jsonify({
        "status": "success",
        "message": "Pedido creado con éxito",
        "id": pedido.id,
        "fecha": fecha.isoformat(),
        "estado": pedido.estado,
        "total_detalles": len(filas)
    }), 201
#---------------------
#FIN -Requests de PEDIDOS
#---------------------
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
        }
    })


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
