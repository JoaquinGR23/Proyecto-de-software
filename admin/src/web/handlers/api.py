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


api_bp = Blueprint('api', __name__, url_prefix='/api/v1')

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
    else:
        return jsonify({
            "status": "success",
            "message": "Autenticación exitosa",
            "user_id": user.id,
            "nombre": user.nombre,
            "apellido": user.apellido,
            "rol": user.rol.nombre
        }), 200

@api_bp.route('/auth/logout', methods=['POST'])
def api_logout():
    # Aquí podrías implementar la lógica de cierre de sesión si estás usando tokens o sesiones.
    return jsonify({"status": "success", "message": "Cierre de sesión exitoso"}), 200


@api_bp.route('/usuarios/cambiar-rol', methods=['POST'])
def api_cambiar_rol():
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

@api_bp.route('/usuarios',methods=['GET'])
def listar_usuarios_api():
    lista = listar_usuarios_busqueda({})  # Llamamos a la función de búsqueda sin filtros para obtener todos los usuarios
    resultado = [{"id": u.id, "email": u.email, "nombre_completo": f"{u.nombre} {u.apellido}", "rol_id": u.rol_id} for u in lista]
    return jsonify(resultado)

@api_bp.route('/usuarios', methods=['POST'])     
def api_crear_usuario():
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
                    "summary": "Autenticar un usuario",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "email": {"type": "string", "example": "usuario"},
                                        "password": {"type": "string", "example": "123456"}
                                    },
                                    "required": ["username", "password"]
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
            }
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
