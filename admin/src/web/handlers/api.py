from flask import Blueprint, jsonify, request, session
from requests import post  
from src.core.database import db
from src.core.models.usuarios import Usuarios
from src.core.Repository.usuarios_repository import (
    crear_usuario,  
    listar_usuarios,
    actualizar_usuario
)
from src.core.services.login_service import autenticar_usuario
from src.core.Repository.personal_repository import (
    listar_personal,
    obtener_personal_por_id,
    crear_personal,
    actualizar_personal,
    eliminar_o_desactivar_personal
)
from src.core.Repository.pedido_repository import obtener_comidas_autorizadas
from src.core.Repository.menu_repository import listar_tipos_menu
from src.core.Repository.tipos_personal_repository import listar_tipos_personal
from datetime import date

#from src.core.services.usuario_service import (
#    obtener_todos_los_usuarios,
#    cambiar_rol_de_usuario,
#    crear_usuario_nuevo)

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
    lista = listar_usuarios()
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


FILTROS_PERMITIDOS = {'dni', 'nombre', 'sector', 'tipo_personal', 'page', 'per_page'}
# 1. Listar personal (con soporte opcional para filtros que envíes por Query Params)
@api_bp.route('/personal', methods=['GET'])
def listar_personal_api():
    # 1. Validar que no envíen parámetros desconocidos (ej: ?casa=123)
    parametros_recibidos = set(request.args.keys())
    parametros_invalidos = parametros_recibidos - FILTROS_PERMITIDOS

    if parametros_invalidos:
        return jsonify({
            "error": f"Filtros no permitidos o inválidos: {', '.join(parametros_invalidos)}"
        }), 400

    # 2. Validar tipos de datos de los parámetros recibidos
    raw_sector = request.args.get('sector')
    raw_tipo_personal = request.args.get('tipo_personal')

    sector_id = request.args.get('sector', type=int)
    tipo_personal_id = request.args.get('tipo_personal', type=int)

    if raw_sector is not None and sector_id is None:
        return jsonify({"error": "El filtro 'sector' debe ser un número entero válido."}), 400

    if raw_tipo_personal is not None and tipo_personal_id is None:
        return jsonify({"error": "El filtro 'tipo_personal' debe ser un número entero válido."}), 400

    dni = request.args.get('dni', type=str)
    nombre = request.args.get('nombre', type=str)

    if dni is not None and not dni.isdigit():
        return jsonify({"error": "El filtro 'dni' debe contener solo números."}), 400

    # 3. Consulta y respuesta
    try:
        lista, total, page, per_page = listar_personal(
            page=1,
            dni=dni,
            nombre_o_apellido=nombre,
            sector_id=sector_id,
            tipo_personal_id=tipo_personal_id
        )
    except Exception as e:
        return jsonify({"error": "Ocurrió un error interno al procesar la solicitud."}), 500

    resultado = [
        {
            "id": p.id,
            "dni": p.dni,
            "nombre": p.nombre,
            "apellido": p.apellido,
            "nombre_completo": f"{p.nombre} {p.apellido}",
            "tipo_personal": p.tipo_personal.nombre if p.tipo_personal else None,
            "sector": p.sector.nombre if p.sector else "Residente",
            "tipo_menu": p.tipo_menu.nombre if p.tipo_menu else None,
            "activo": p.activo
        }
        for p in lista
    ]

    return jsonify(resultado), 200

# 2. Detalle de una persona por ID
@api_bp.route('/personal/<int:person_id>', methods=['GET'])
def obtener_persona_api(person_id):
    persona = obtener_personal_por_id(person_id)
    if not persona:
        return jsonify({"error": "Persona no encontrada"}), 404

    resultado = {
        "id": persona.id,
        "dni": persona.dni,
        "nombre": persona.nombre,
        "apellido": persona.apellido,
        "tipo_personal_id": persona.tipo_personal_id,
        "tipo_personal": persona.tipo_personal.nombre if persona.tipo_personal else None,
        "sector_id": persona.sector_id,
        "sector": persona.sector.nombre if persona.sector else "Residente",
        "tipo_menu_id": persona.tipo_menu_id,
        "tipo_menu": persona.tipo_menu.nombre if persona.tipo_menu else None,
        "activo": persona.activo
    }
    return jsonify(resultado), 200

# 3. Crear una nueva persona
@api_bp.route('/personal', methods=['POST'])
def crear_persona_api():
    data = request.get_json() or {}

    payload = {
        "dni": data.get("dni"),
        "firstname": data.get("nombre"),
        "lastname": data.get("apellido"),
        "staff_type_id": data.get("tipo_personal_id"),
        "menu_type_id": data.get("tipo_menu_id"),
        "sector_id": data.get("sector_id"),
    }

    exito, persona, errores = crear_personal(payload)

    if not exito:
        if "dni_existente" in errores:
            return jsonify({
                "error": "Conflicto de datos",
                "detalles": {"DNI": errores["dni_existente"]}
            }), 409

        # 3. Error 400: Datos faltantes o formatos inválidos
        return jsonify({
            "error": "Error de validación",
            "detalles": errores
        }), 400

    # Construimos la respuesta con todos los datos de la entidad recién persistida
    resultado = {
        "id": persona.id,
        "dni": persona.dni,
        "nombre": persona.nombre,
        "apellido": persona.apellido,
        "nombre_completo": f"{persona.nombre} {persona.apellido}",
        "tipo_personal_id": persona.tipo_personal_id,
        "tipo_personal": persona.tipo_personal.nombre if persona.tipo_personal else None,
        "sector_id": persona.sector_id,
        "sector": persona.sector.nombre if persona.sector else "Residente",
        "tipo_menu_id": persona.tipo_menu_id,
        "tipo_menu": persona.tipo_menu.nombre if persona.tipo_menu else None,
        "activo": persona.activo
    }

    return jsonify(resultado), 201

# 4. Editar una persona existente
@api_bp.route('/personal/<int:person_id>', methods=['PUT'])
def editar_persona_api(person_id):
    persona = obtener_personal_por_id(person_id)
    if not persona:
        return jsonify({"error": "Persona no encontrada"}), 404

    data = request.get_json() or {}

    payload = {
        "dni": data.get("dni", persona.dni),
        "firstname": data.get("nombre", persona.nombre),
        "lastname": data.get("apellido", persona.apellido),
        "staff_type_id": data.get("tipo_personal_id", persona.tipo_personal_id),
        "menu_type_id": data.get("tipo_menu_id", persona.tipo_menu_id),
        # Si el usuario envió un sector_id en el JSON se pasa; si no, se manda None
        # para que el validador decida según el tipo de personal
        "sector_id": data.get("sector_id", persona.sector_id if data.get("tipo_personal_id") is None else None),
        "is_active": data.get("activo", persona.activo),
    }

    exito, persona_act, errores = actualizar_personal(person_id, payload)

    if not exito:
        # 3. Error 409: DNI duplicado
        if "dni_existente" in errores:
                    return jsonify({
                        "error": "Conflicto de datos",
                        "detalles": {"DNI": errores["dni_existente"]}
                    }), 409

        # 4. Error 400: Datos de entrada inválidos / faltantes
        return jsonify({
            "error": "Datos de entrada inválidos",
            "detalles": errores
        }), 400
    resultado = {
        "id": persona_act.id,
        "dni": persona_act.dni,
        "nombre": persona_act.nombre,
        "apellido": persona_act.apellido,
        "nombre_completo": f"{persona_act.nombre} {persona_act.apellido}",
        "tipo_personal_id": persona_act.tipo_personal_id,
        "tipo_personal": persona_act.tipo_personal.nombre if persona_act.tipo_personal else None,
        "sector_id": persona_act.sector_id,
        "sector": persona_act.sector.nombre if persona_act.sector else "Residente",
        "tipo_menu_id": persona_act.tipo_menu_id,
        "tipo_menu": persona_act.tipo_menu.nombre if persona_act.tipo_menu else None,
        "activo": persona_act.activo
    }

    return jsonify({"mensaje": "Personal actualizado correctamente"}, resultado), 200

# 5. Eliminar / Desactivar según reglas del dominio
@api_bp.route('/personal/<int:person_id>', methods=['DELETE'])
def eliminar_persona_api(person_id):
    exito, accion, mensaje = eliminar_o_desactivar_personal(person_id)

    if not exito:
        if accion == "not_found":
            return jsonify({
                "error": "Recurso no encontrado",
                "mensaje": mensaje
            }), 404

    return jsonify({"mensaje": mensaje, "accion": accion}), 200



@api_bp.route('/authorized-meals', methods=['GET'])
def consultar_comidas_autorizadas_api():
    # 1. Captura de parámetros HTTP
    fecha = request.args.get('fecha', type=str)
    dni = request.args.get('dni', type=str)
    nombre = request.args.get('nombre', type=str)
    sector_id = request.args.get('sector', type=int)
    tipo_comida = request.args.get('tipo_comida', type=str)

    # 2. Delegación a la capa de negocio/repositorio
    exito, mensaje_error, resultados = obtener_comidas_autorizadas(
        fecha=fecha,
        dni=dni,
        nombre=nombre,
        sector_id=sector_id,
        tipo_comida=tipo_comida
    )

    if not exito:
        return jsonify({"error": mensaje_error}), 400

    # 3. Formateo de respuesta JSON
    respuesta = [
        {
            "detalle_id": detalle.id,
            "pedido_id": pedido.id,
            "fecha": pedido.fecha.isoformat(),
            "persona": {
                "id": persona.id,
                "dni": persona.dni,
                "nombre_completo": f"{persona.nombre} {persona.apellido}",
                "sector": sector.nombre if sector else "Sin Sector"
            },
            "comida": {
                "tipo_comida": detalle.tipo_comida,
                "tipo_menu": tipo_menu.nombre,
                "condicion": detalle.condicion
            },
            "entregado": getattr(detalle, 'entregado', False)
        }
        for detalle, pedido, persona, sector, tipo_menu in resultados
    ]

    return jsonify(respuesta), 200

@api_bp.route('/authorized-meals/<int:person_id>', methods=['GET'])
def consultar_comidas_autorizadas_persona_api(person_id):
    # 1. Validar que la persona existe (Requisito: Errores 404)
    persona = obtener_personal_por_id(person_id)
    if not persona:
        return jsonify({"error": f"Persona con ID {person_id} no encontrada"}), 404

    # 2. Fecha por defecto: Hoy (YYYY-MM-DD)
    fecha_param = request.args.get('fecha', type=str)
    if not fecha_param:
        fecha_param = date.today().isoformat()

    # 3. Reutilizamos la función del repositorio pasando person_id y fecha
    exito, mensaje_error, resultados = obtener_comidas_autorizadas(
        person_id=person_id,
        fecha=fecha_param
    )

    if not exito:
        return jsonify({"error": mensaje_error}), 400

    # 4. Estructurar respuesta para la persona en esa fecha
    comidas = []
    for detalle, pedido, persona_obj, sector, tipo_menu in resultados:
        comidas.append({
            "detalle_id": detalle.id,
            "pedido_id": pedido.id,
            "tipo_comida": detalle.tipo_comida,
            "tipo_menu": tipo_menu.nombre,
            "condicion": detalle.condicion,
            "entregado": getattr(detalle, 'entregado', False)
        })

    respuesta = {
        "fecha": fecha_param,
        "persona": {
            "id": persona.id,
            "dni": persona.dni,
            "nombre_completo": f"{persona.nombre} {persona.apellido}",
            "sector": persona.sector.nombre if persona.sector else "Sin Sector"
        },
        "comidas_autorizadas": comidas
    }

    return jsonify(respuesta), 200

@api_bp.route('/menu-types', methods=['GET'])
def listar_tipos_menu_api():
    tipos_menu = listar_tipos_menu()

    resultado = [
        {
            "id": tm.id,
            "nombre": tm.nombre
        }
        for tm in tipos_menu
    ]

    return jsonify(resultado), 200

@api_bp.route('/personal-types', methods=['GET'])
def listar_tipos_personal_api():
    tipos = listar_tipos_personal()

    resultado = [
        {
            "id": tp.id,
            "nombre": tp.nombre
        }
        for tp in tipos
    ]

    return jsonify(resultado), 200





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
            },

        }
    })
