


from flask import Blueprint, jsonify




swagger_api_bp = Blueprint('swagger_api', __name__, url_prefix='/api/v1')



# region - Swagger Spec


@swagger_api_bp.route('/swagger.json')
def swagger_spec():
    """Devuelve la especificación OpenAPI que consume Swagger UI."""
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
            },
            "schemas": {
                "ApiError": {
                    "type": "object",
                    "properties": {
                        "status": {"type": "integer", "example": 400},
                        "message": {"type": "string", "example": "Error de validación"},
                        "errors": {"type": "object", "additionalProperties": {"type": "array", "items": {"type": "string"}}, "nullable": True}
                    },
                    "required": ["status", "message"]
                }
            }
        },
        "security": [
            {"BearerAuth": []}
        ],
        "tags": [
            {
                "name": "Autenticación",
                "description": "Login, logout y datos del usuario autenticado"
            },
            {
                "name": "Sectores y datos generales",
                "description": "Sectores, tipos de menú, tipos de personal y configuración global"
            },
            {
                "name": "Personal",
                "description": "Gestión de personal (listado, detalle, creación, edición, eliminación y consulta por sector)"
            },
            {
                "name": "Pedidos (Jefe de Servicio)",
                "description": "Creación, listado, detalle, modificación y eliminación de pedidos de comidas"
            },
            {
                "name": "Autorizaciones (Servicio de Alimentación)",
                "description": "Listado, detalle, autorización y rechazo de pedidos por Servicio de Alimentación"
            },
            {
                "name": "Cupos",
                "description": "Gestión de cupos por sector y tipo de comida"
            },
            {
                "name": "Comidas autorizadas",
                "description": "Consulta de comidas autorizadas global y por persona"
            },
            {
                "name": "Entregas",
                "description": "Registro y consulta de entregas de comidas"
            },
            {
                "name": "Resúmenes",
                "description": "Reportes y resúmenes agregados"
            },
            {
                "name": "Usuarios y sistema",
                "description": "Gestión de usuarios, cambio de rol y estado de la API"
            }
        ],
        "paths": {
            "/api/v1/status": {
                "get": {
                    "tags": ["Usuarios y sistema"],
                    "summary": "Verificar estado de la API",
                    "security": [],
                    "description": "Endpoint público, sin token. Responde 200 mientras el servidor esté funcionando y sirve para verificar que hay conexión con la API. No indica si el sitio está habilitado; para eso se consulta /configuration. También responde 200 en modo mantenimiento.",
                    "responses": {"200": {"description": "API Activa"}}
                }
            },
            "/api/v1/usuarios": {
                "get": {
                    "tags": ["Usuarios y sistema"],
                    "summary": "Obtener la lista paginada de usuarios",
                    "parameters": [
                        {"name": "page", "in": "query", "schema": {"type": "integer", "default": 1}, "description": "Número de página"}
                    ],
                    "responses": {
                        "200": {"description": "Listado paginado: items, page, per_page, total y total_pages"},
                        "401": {"description": "Token inválido o expirado"},
                        "403": {"description": "Sin permiso usuarios.ver"}
                    }
                },
                "post": {
                    "tags": ["Usuarios y sistema"],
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
                                        "contrasena": {"type": "string", "example": "Clave12345", "description": "Mínimo 8 caracteres"},
                                        "confirmar_contrasena": {"type": "string", "example": "Clave12345", "description": "Debe coincidir con contrasena"},
                                        "dni": {"type": "string", "example": "12345678"},
                                        "rol_id": {"type": "integer", "example": 1},
                                        "sector_id": {
                                            "type": "integer",
                                            "nullable": True,
                                            "example": None,
                                            "description": "Opcional. Solo se usa si el rol es Jefe de Servicio (debe ser un sector activo)"
                                        }
                                    },
                                    "required": ["nombre", "apellido", "email", "contrasena", "confirmar_contrasena", "dni", "rol_id"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "201": {"description": "Usuario creado exitosamente"},
                        "400": {"description": "Error de validación en los datos proporcionados"},
                        "401": {"description": "Token inválido o expirado"},
                        "403": {"description": "No tienes permisos para crear usuarios"}
                    }
                }
            },
            "/api/v1/usuarios/{user_id}": {
                "put": {
                    "tags": ["Usuarios y sistema"],
                    "summary": "Editar un usuario existente",
                    "description": "Permite modificar los datos de un usuario. Para el rol Jefe de Servicio, el sector_id puede enviarse como null o vacío.",
                    "parameters": [
                        {
                            "name": "user_id",
                            "in": "path",
                            "required": True,
                            "description": "ID numérico del usuario a editar",
                            "schema": {"type": "integer"}
                        }
                    ],
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "nombre": {"type": "string", "example": "Juan Modificado"},
                                        "apellido": {"type": "string", "example": "Pérez"},
                                        "email": {"type": "string", "example": "juan@example.com"},
                                        "dni": {"type": "string", "example": "12345678"},
                                        "rol_id": {"type": "integer", "example": 3},
                                        "sector_id": {
                                            "type": "integer", 
                                            "nullable": True,
                                            "example": None,
                                            "description": "ID del sector, o null si es Jefe de Servicio sin asignación"
                                        },
                                        "contrasena": {"type": "string", "example": "nueva123456", "description": "Opcional: si se omite se conserva la actual"},
                                        "confirmar_contrasena": {"type": "string", "example": "nueva123456", "description": "Obligatoria si se envía contrasena; debe coincidir"}
                                    },
                                    "required": ["nombre", "apellido", "email", "dni", "rol_id"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {"description": "Usuario actualizado exitosamente"},
                        "400": {"description": "Error de validación en los datos proporcionados"},
                        "401": {"description": "Token inválido o expirado"},
                        "403": {"description": "No tienes permisos de administrador"},
                        "404": {"description": "Usuario no encontrado"}
                    }
                }
            },
            "/api/v1/auth/login": {
                "post": {
                    "tags": ["Autenticación"],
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
                        "200": {"description": "Autenticación exitosa. Devuelve token y datos del usuario"},
                        "401": {"description": "Usuario o contraseña incorrectos | Usuario inactivo"},
                        "403": {"description": "Los administradores deben ingresar desde la aplicación de administración"},
                        "503": {"description": "Sitio en mantenimiento"}
                    }
                }
            },
            "/api/v1/auth/google": {
                "post": {
                    "tags": ["Autenticación"],
                    "summary": "Iniciar sesión con Google ID token y obtener token JWT",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "id_token": {"type": "string", "example": "eyJ..."}
                                    },
                                    "required": ["id_token"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {"description": "Autenticación exitosa. Devuelve token y datos del usuario"},
                        "400": {"description": "Falta id_token o body inválido"},
                        "401": {"description": "Token de Google inválido o vencido"},
                        "403": {"description": "Usuario no existe, inactivo, rol no permitido o administrador. Mensaje: solicitar el alta al Administrador o administradores deben usar aplicación de administración"},
                        "502": {"description": "No se pudo verificar el token con Google"},
                        "503": {"description": "Sitio en mantenimiento"}
                    }
                }
            },
            "/api/v1/auth/logout": {
                "post": {
                    "tags": ["Autenticación"],
                    "summary": "Cerrar sesión de un usuario",
                    "responses": {"200": {"description": "Cierre de sesión exitoso"}}
                }
            },

            "/api/v1/requests": {
                "get": {
                    "tags": ["Pedidos (Jefe de Servicio)"],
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
                    "tags": ["Pedidos (Jefe de Servicio)"],
                    "summary": "Crear pedidos de comidas con periodicidad (Jefe de Servicio)",
                    "description": "El sector se toma del usuario autenticado. Se crea un pedido por cada día que cubre la carga: diaria = 1 día; semanal = 7 días desde la fecha de inicio; mensual = hasta el día anterior al mismo día del mes siguiente. Si alguno de los días ya tiene pedido no se crea ninguno (409). Las personas que exceden el cupo quedan como Excepción. Solo admite fechas cuyo horario de corte (hora límite del día anterior) no haya pasado; si alguna fecha lo superó no se registra ningún día.",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "periodicidad": {
                                            "type": "string",
                                            "enum": ["diaria", "semanal", "mensual"],
                                            "default": "diaria",
                                            "description": "Si se omite se asume diaria"
                                        },
                                        "fecha": {
                                            "type": "string",
                                            "format": "date",
                                            "description": "Día de inicio de la carga (AAAA-MM-DD)",
                                            "example": "2026-10-20"
                                        },
                                        "fecha_hasta": {
                                            "type": "string",
                                            "format": "date",
                                            "description": "Opcional. Si se envía debe coincidir con el fin calculado según la periodicidad",
                                            "example": "2026-10-20"
                                        },
                                        "excluded_dates": {
                                            "type": "array",
                                            "items": {"type": "string", "format": "date"},
                                            "description": "Opcional. Días del rango que no se piden (por ejemplo francos o fines de semana). Deben estar dentro del rango de la carga y no pueden ser todos",
                                            "example": ["2026-10-24", "2026-10-25"]
                                        },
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
                        "201": {"description": "Pedidos creados. Devuelve 'creados' (id, fecha, estado y total_detalles de cada uno)"},
                        "400": {"description": "Datos inválidos: periodicidad, fecha (formato), alguna fecha ya pasó o superó su horario de corte (el mensaje indica cuáles), fecha_hasta que no coincide, excluded_dates inválido (fuera del rango o todos los días), falta el detalle, persona inactiva o de otro sector"},
                        "401": {"description": "Falta el token o es inválido"},
                        "403": {"description": "El usuario no tiene permiso pedidos.crear"},
                        "409": {"description": "Alguna fecha ya tiene pedido (no se registra ningún día; devuelve en errors.fechas cada fecha con el request_id del pedido existente), o un Residente ya tiene esa comida en esa fecha en el pedido de otro sector (el mensaje indica persona, fecha, comida y sector)"}
                    }
                }
            },
            "/api/v1/requests/validation": {
                "post": {
                    "tags": ["Pedidos (Jefe de Servicio)"],
                    "summary": "Validar un pedido antes de confirmarlo (Jefe de Servicio)",
                    "description": "Recibe lo mismo que POST /requests pero no crea nada. Informa qué Residentes ya tienen alguna de las comidas pedidas por otro sector en las fechas de la carga (sin contar los días excluidos ni los pedidos rechazados).",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "periodicidad": {"type": "string", "enum": ["diaria", "semanal", "mensual"], "default": "diaria"},
                                        "fecha": {"type": "string", "format": "date", "example": "2026-10-20"},
                                        "excluded_dates": {"type": "array", "items": {"type": "string", "format": "date"}},
                                        "comidas": {
                                            "type": "object",
                                            "additionalProperties": {"type": "array", "items": {"type": "integer"}},
                                            "example": {"almuerzo": [1, 3], "cena": [1]}
                                        }
                                    },
                                    "required": ["fecha", "comidas"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {"description": "Devuelve 'conflictos': lista (vacía si no hay) con persona, tipo_comida, sector y fechas de cada residente que ya tiene esa comida en otro sector"},
                        "400": {"description": "Datos inválidos (los mismos controles de fecha, periodicidad y detalle que POST /requests)"},
                        "401": {"description": "Falta el token o es inválido"},
                        "403": {"description": "El usuario no tiene permiso pedidos.crear"}
                    }
                }
            },
            "/api/v1/auth/me": {
                "get": {
                    "tags": ["Autenticación"],
                    "summary": "Consultar los datos del usuario autenticado actualmente",
                    "description": "Retorna el perfil completo del usuario dueño del token JWT vigente.",
                    "responses": {
                        "200": {
                            "description": "Datos del perfil obtenidos correctamente",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "id": {"type": "integer", "example": 5},
                                            "nombre": {"type": "string", "example": "Carlos"},
                                            "apellido": {"type": "string", "example": "Gómez"},
                                            "email": {"type": "string", "example": "jefe.medicina@hospital.com"},
                                            "rol": {"type": "string", "example": "Jefe de Servicio"},
                                            "sector": {
                                                "type": "object",
                                                "nullable": True,
                                                "properties": {
                                                    "id": {"type": "integer", "example": 2},
                                                    "nombre": {"type": "string", "example": "Sector 1"}
                                                },
                                                "example": None
                                            }
                                        }
                                    }
                                }
                            }
                        },
                        "401": {"description": "Token ausente, inválido, expirado o usuario inhabilitado"}
                    }
                }
            },
            "/api/v1/requests/{request_id}": {
                "get": {
                    "tags": ["Pedidos (Jefe de Servicio)"],
                    "summary": "Obtener el detalle de un pedido (Jefe de Servicio, solo de su sector)",
                    "parameters": [
                        {"name": "request_id", "in": "path", "required": True, "schema": {"type": "integer", "example": 1}}
                    ],
                    "responses": {
                        "200": {"description": "Detalle del pedido: id, fecha, estado, comidas (cada persona incluye condicion, autorizado, activo y tipo_personal_id), totales_pedidos y updated_at (fecha y hora de la última modificación, ISO 8601). Si el pedido está rechazado incluye motivo_rechazo. Si ya fue revisado por Alimentación incluye totales_autorizados, aparte de lo pedido"},
                        "401": {"description": "Falta el token o es inválido"},
                        "403": {"description": "No es Jefe de Servicio o el pedido es de otro sector"},
                        "404": {"description": "El pedido no existe"}
                    }
                },
                "put": {
                    "tags": ["Pedidos (Jefe de Servicio)"],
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
                        "400": {"description": "Datos inválidos, o el pedido (o la nueva fecha) ya pasó o superó su horario de corte"},
                        "401": {"description": "Falta el token o es inválido"},
                        "403": {"description": "No es Jefe de Servicio o el pedido es de otro sector"},
                        "404": {"description": "El pedido no existe"},
                        "409": {"description": "El pedido ya fue autorizado o rechazado, o un Residente ya tiene esa comida en esa fecha en el pedido de otro sector (el mensaje indica persona, fecha, comida y sector)"}
                    }
                },
                "delete": {
                    "tags": ["Pedidos (Jefe de Servicio)"],
                    "summary": "Eliminar un pedido pendiente (Jefe de Servicio, solo de su sector)",
                    "parameters": [
                        {"name": "request_id", "in": "path", "required": True, "schema": {"type": "integer", "example": 1}}
                    ],
                    "responses": {
                        "204": {"description": "Pedido eliminado"},
                        "401": {"description": "Falta el token o es inválido"},
                        "403": {"description": "Sin permiso o el pedido es de otro sector"},
                        "400": {"description": "El pedido ya pasó o superó su horario de corte"},
                        "404": {"description": "El pedido no existe"},
                        "409": {"description": "El pedido ya fue autorizado o rechazado"}
                    }
                }
            },
            "/api/v1/authorizations": {
                "get": {
                    "tags": ["Autorizaciones (Servicio de Alimentación)"],
                    "summary": "Listar pedidos de todos los sectores para autorización (Servicio de Alimentación)",
                    "description": "Requiere permiso pedidos.autorizar. Devuelve pedidos paginados con totales pedidos y autorizados por separado. Los pedidos en estado confirmado son los pendientes.",
                    "parameters": [
                        {"name": "fecha_desde", "in": "query", "schema": {"type": "string", "format": "date"}, "description": "Fecha mínima (AAAA-MM-DD)"},
                        {"name": "fecha_hasta", "in": "query", "schema": {"type": "string", "format": "date"}, "description": "Fecha máxima (AAAA-MM-DD)"},
                        {"name": "sector_id", "in": "query", "schema": {"type": "integer"}, "description": "Filtrar por sector (opcional)"},
                        {"name": "tipo_comida", "in": "query", "schema": {"type": "string", "enum": ["desayuno", "almuerzo", "merienda", "cena"]}, "description": "Filtrar por tipo de comida"},
                        {"name": "tipo_menu_id", "in": "query", "schema": {"type": "integer"}, "description": "Filtrar por tipo de menú"},
                        {"name": "estado", "in": "query", "schema": {"type": "string", "enum": ["confirmado", "autorizado", "rechazado"]}, "description": "Filtrar por estado del pedido"},
                        {"name": "page", "in": "query", "schema": {"type": "integer", "default": 1}, "description": "Número de página"}
                    ],
                    "responses": {
                        "200": {"description": "Listado paginado de pedidos con totales pedidos y autorizados"},
                        "400": {"description": "Filtro inválido (fecha, tipo de comida o estado)"},
                        "401": {"description": "Falta el token o es inválido"},
                        "403": {"description": "Sin permiso pedidos.autorizar"}
                    }
                }
            },
            "/api/v1/authorizations/{auth_id}": {
                "get": {
                    "tags": ["Autorizaciones (Servicio de Alimentación)"],
                    "summary": "Detalle completo de un pedido para autorización (Servicio de Alimentación)",
                    "description": "Requiere permiso pedidos.autorizar. Devuelve detalle discriminado por comida y tipo de menú, con personas, condición, autorizado, y totales pedidos/autorizados por separado.",
                    "parameters": [
                        {"name": "auth_id", "in": "path", "required": True, "schema": {"type": "integer", "example": 1}}
                    ],
                    "responses": {
                        "200": {"description": "Detalle del pedido para autorización"},
                        "401": {"description": "Falta el token o es inválido"},
                        "403": {"description": "Sin permiso pedidos.autorizar"},
                        "404": {"description": "El pedido no existe"}
                    }
                },
                "put": {
                    "tags": ["Autorizaciones (Servicio de Alimentación)"],
                    "summary": "Autoriza un pedido completo (Servicio de Alimentación)",
                    "description": "Requiere permiso pedidos.autorizar. Body: {\"solicitudes\": [{\"id\": <detalle_id>, \"autorizado\": true|false}, ...]}. La lista debe cubrir TODAS las solicitudes del pedido. Transacción todo-o-nada: marca cada detalle y pasa el pedido a estado autorizado con revisado_por y revisado_en.",
                    "parameters": [
                        {"name": "auth_id", "in": "path", "required": True, "schema": {"type": "integer", "example": 1}}
                    ],
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "solicitudes": {
                                            "type": "array",
                                            "items": {
                                                "type": "object",
                                                "properties": {
                                                    "id": {"type": "integer", "example": 1},
                                                    "autorizado": {"type": "boolean", "example": True}
                                                },
                                                "required": ["id", "autorizado"]
                                            },
                                            "minItems": 1
                                        }
                                    },
                                    "required": ["solicitudes"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {"description": "Pedido autorizado con totales resultantes"},
                        "400": {"description": "Body inválido, solicitudes faltantes o ids ajenos al pedido"},
                        "401": {"description": "Falta el token o es inválido"},
                        "403": {"description": "Sin permiso pedidos.autorizar"},
                        "404": {"description": "El pedido no existe"},
                        "409": {"description": "El pedido no está en estado confirmado (ya autorizado/rechazado) o conflicto de concurrencia"}
                    }
                }
            },
            "/api/v1/authorizations/{auth_id}/reject": {
                "post": {
                    "tags": ["Autorizaciones (Servicio de Alimentación)"],
                    "summary": "Rechaza un pedido completo (Servicio de Alimentación)",
                    "description": "Requiere permiso pedidos.autorizar. Body opcional: {\"motivo_rechazo\": \"texto\"}. Pasa el estado a rechazado con revisado_por, revisado_en y motivo_rechazo. Los detalles no se tocan. Un pedido rechazado no queda disponible para entrega pero sí visible en historial.",
                    "parameters": [
                        {"name": "auth_id", "in": "path", "required": True, "schema": {"type": "integer", "example": 1}}
                    ],
                    "requestBody": {
                        "required": False,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "motivo_rechazo": {"type": "string", "example": "Cupo excedido sin justificación"}
                                    }
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {"description": "Pedido rechazado"},
                        "401": {"description": "Falta el token o es inválido"},
                        "403": {"description": "Sin permiso pedidos.autorizar"},
                        "404": {"description": "El pedido no existe"},
                        "409": {"description": "El pedido no está en estado confirmado (ya autorizado/rechazado)"}
                    }
                }
            },
            "/api/v1/authorization-dates": {
                "get": {
                    "tags": ["Autorizaciones (Servicio de Alimentación)"],
                    "summary": "Obtiene fechas con pedidos registrados en un rango (Servicio de Alimentación)",
                    "description": "Requiere permiso pedidos.autorizar. Devuelve el listado de fechas dentro del rango indicado que tienen pedidos registrados, junto con la cantidad de pedidos pendientes, autorizados y rechazados por cada fecha. Se utiliza para marcar los días con datos en el calendario.",
                    "parameters": [
                        {
                            "name": "fecha_desde",
                            "in": "query",
                            "required": True,
                            "schema": {"type": "string", "format": "date", "example": "2026-11-01"},
                            "description": "Fecha de inicio del rango (YYYY-MM-DD)"
                        },
                        {
                            "name": "fecha_hasta",
                            "in": "query",
                            "required": True,
                            "schema": {"type": "string", "format": "date", "example": "2026-11-30"},
                            "description": "Fecha de fin del rango (YYYY-MM-DD)"
                        },
                        {
                            "name": "sector_id",
                            "in": "query",
                            "required": False,
                            "schema": {"type": "integer", "example": 1},
                            "description": "ID del sector para filtrar los pedidos"
                        },
                        {
                            "name": "estado",
                            "in": "query",
                            "required": False,
                            "schema": {"type": "string", "example": "confirmado"},
                            "description": "Estado del pedido para filtrar los resultados"
                        }
                    ],
                    "responses": {
                        "200": {"description": "Listado de fechas con pedidos y sus cantidades por estado"},
                        "400": {"description": "Falta el rango de fechas (fecha_desde / fecha_hasta) o es inválido"},
                        "401": {"description": "Falta el token o es inválido"},
                        "403": {"description": "Sin permiso pedidos.autorizar"}
                    }
                }
            },
            "/api/v1/quotas": {
                "get": {
                    "tags": ["Cupos"],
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
                    "tags": ["Cupos"],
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
                    "tags": ["Cupos"],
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
                    "tags": ["Cupos"],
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
                },
                "delete": {
                    "tags": ["Cupos"],
                    "summary": "Eliminar un cupo",
                    "description": "Requiere permiso cupos.eliminar (Administrador, Servicio de Alimentación). Jefe de Servicio y Sector Comedor no pueden eliminar.",
                    "parameters": [
                        {"name": "id", "in": "path", "required": True, "schema": {"type": "integer"}}
                    ],
                    "responses": {
                        "200": {"description": "Cupo eliminado"},
                        "401": {"description": "Falta token o inválido"},
                        "403": {"description": "Sin permiso cupos.eliminar"},
                        "404": {"description": "Cupo no encontrado"}
                    }
                }
            },
            "/api/v1/personal": {
                "get": {
                    "tags": ["Personal"],
                    "summary": "Obtener una lista del personal filtrado según los parámetros enviados",
                    "parameters": [
                        {
                            "name": "sector",
                            "in": "query",
                            "required": False,
                            "schema": {"type": "integer"},
                            "description": "ID del sector a filtrar (ignorado si el usuario es Jefe de Servicio)"
                        },
                        {
                            "name": "tipo_personal",
                            "in": "query",
                            "required": False,
                            "schema": {"type": "integer"},
                            "description": "ID del tipo de personal a filtrar"
                        },
                        {
                            "name": "dni",
                            "in": "query",
                            "required": False,
                            "schema": {"type": "string"},
                            "description": "DNI del personal (solo números)"
                        },
                        {
                            "name": "nombre",
                            "in": "query",
                            "required": False,
                            "schema": {"type": "string"},
                            "description": "Búsqueda por nombre o apellido"
                        },
                        {
                            "name": "activo",
                            "in": "query",
                            "required": False,
                            "schema": {"type": "string", "enum": ["true", "false", "todos"], "default": "true"},
                            "description": "Filtrar por estado: true (activos), false (inactivos) o todos (ambos). Por defecto solo activos"
                        },
                        {
                            "name": "page",
                            "in": "query",
                            "required": False,
                            "schema": {"type": "integer", "default": 1},
                            "description": "Número de página (por defecto 1)"
                        },
                        {
                            "name": "order_by",
                            "in": "query",
                            "required": False,
                            "schema": {
                                "type": "string",
                                "enum": ["apellido_nombre", "dni", "fecha_creacion"],
                                "default": "apellido_nombre"
                            },
                            "description": "Criterio de ordenamiento: apellido y nombre, DNI o fecha de creación"
                        },
                        {
                            "name": "order_dir",
                            "in": "query",
                            "required": False,
                            "schema": {"type": "string", "enum": ["asc", "desc"], "default": "asc"},
                            "description": "Sentido del ordenamiento: ascendente (asc) o descendente (desc)"
                        },
                        
                    ],
                    "responses": {
                        "200": {
                            "description": "Lista del personal obtenida correctamente",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "data": {
                                                "type": "array",
                                                "items": {
                                                    "type": "object",
                                                    "properties": {
                                                        "id": {"type": "integer", "example": 12},
                                                        "dni": {"type": "string", "example": "38123456"},
                                                        "nombre": {"type": "string", "example": "Juan"},
                                                        "apellido": {"type": "string", "example": "Pérez"},
                                                        "nombre_completo": {"type": "string", "example": "Juan Pérez"},
                                                        "tipo_personal": {"type": "string", "nullable": True, "example": "Médico"},
                                                        "sector": {"type": "string", "example": "Guardia"},
                                                        "tipo_menu": {"type": "string", "nullable": True, "example": "General"},
                                                        "activo": {"type": "boolean", "example": True}
                                                    }
                                                }
                                            },
                                            "pagination": {
                                                "type": "object",
                                                "properties": {
                                                    "page": {"type": "integer", "example": 1},
                                                    "per_page": {"type": "integer", "example": 25},
                                                    "total": {"type": "integer", "example": 42},
                                                    "total_pages": {"type": "integer", "example": 2}
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                        },
                        "400": {
                            "description": "Parámetros inválidos o filtros no permitidos",
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/ApiError"}
                                }
                            }
                        },
                        "401": {"description": "No autorizado (token no enviado o inválido)"},
                        "403": {"description": "Acceso prohibido (falta de permisos)"}
                    }
                },
                "post": {
                                    "tags": ["Personal"],
                                    "summary": "Crear un nuevo miembro del personal",
                                    "requestBody": {
                                        "required": True,
                                        "content": {
                                            "application/json": {
                                                "schema": {
                                                    "type": "object",
                                                    "properties": {
                                                        "dni": {"type": "string", "example": "38123456"},
                                                        "nombre": {"type": "string", "example": "Juan"},
                                                        "apellido": {"type": "string", "example": "Pérez"},
                                                        "tipo_personal_id": {"type": "integer", "example": 1},
                                                        "sector_id": {"type": "integer", "nullable": True, "example": 3},
                                                        "tipo_menu_id": {"type": "integer", "nullable": True, "example": 2}
                                                    },
                                                    "required": ["dni", "nombre", "apellido", "tipo_personal_id"]
                                                }
                                            }
                                        }
                                    },
                                    "responses": {
                                        "201": {
                                            "description": "Personal creado exitosamente",
                                            "content": {
                                                "application/json": {
                                                    "schema": {
                                                        "type": "object",
                                                        "properties": {
                                                            "id": {"type": "integer", "example": 15},
                                                            "dni": {"type": "string", "example": "38123456"},
                                                            "nombre": {"type": "string", "example": "Juan"},
                                                            "apellido": {"type": "string", "example": "Pérez"},
                                                            "nombre_completo": {"type": "string", "example": "Juan Pérez"},
                                                            "tipo_personal_id": {"type": "integer", "example": 1},
                                                            "tipo_personal": {"type": "string", "example": "Médico"},
                                                            "sector_id": {"type": "integer", "nullable": True, "example": 3},
                                                            "sector": {"type": "string", "example": "Guardia"},
                                                            "tipo_menu_id": {"type": "integer", "nullable": True, "example": 2},
                                                            "tipo_menu": {"type": "string", "example": "General"},
                                                            "activo": {"type": "boolean", "example": True}
                                                        }
                                                    }
                                                }
                                            }
                                        },
                                        "400": {
                                            "description": "Error de validación en los datos ingresados",
                                            "content": {
                                                "application/json": {
                                                    "schema": {"$ref": "#/components/schemas/ApiError"}
                                                }
                                            }
                                        },
                                        "401": {"description": "No autorizado (token no enviado o inválido)"},
                                        "403": {
                                            "description": "Permisos insuficientes (p. ej. Jefe de Servicio creando un Residente o intentando crear en otro sector)",
                                            "content": {
                                                "application/json": {
                                                    "schema": {"$ref": "#/components/schemas/ApiError"}
                                                }
                                            }
                                        },
                                        "409": {
                                            "description": "Conflicto de datos (DNI ya registrado)",
                                            "content": {
                                                "application/json": {
                                                    "schema": {"$ref": "#/components/schemas/ApiError"}
                                                }
                                            }
                                        }
                                    }
                                },
            },
            "/api/v1/personal/{person_id}": {
                "get": {
                    "tags": ["Personal"],
                    "summary": "Obtener el detalle de una persona por su ID",
                    "parameters": [
                        {
                            "name": "person_id",
                            "in": "path",
                            "required": True,
                            "schema": {"type": "integer"},
                            "description": "ID del miembro del personal a consultar"
                        }
                    ],
                    "responses": {
                        "200": {
                            "description": "Detalles de la persona obtenidos correctamente",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "id": {"type": "integer", "example": 12},
                                            "dni": {"type": "string", "example": "38123456"},
                                            "nombre": {"type": "string", "example": "Juan"},
                                            "apellido": {"type": "string", "example": "Pérez"},
                                            "tipo_personal_id": {"type": "integer", "nullable": True, "example": 1},
                                            "tipo_personal": {"type": "string", "nullable": True, "example": "Médico"},
                                            "sector_id": {"type": "integer", "nullable": True, "example": 3},
                                            "sector": {"type": "string", "example": "Guardia"},
                                            "tipo_menu_id": {"type": "integer", "nullable": True, "example": 2},
                                            "tipo_menu": {"type": "string", "nullable": True, "example": "General"},
                                            "activo": {"type": "boolean", "example": True}
                                        }
                                    }
                                }
                            }
                        },
                        "401": {"description": "No autorizado (token no enviado o inválido)"},
                        "403": {
                            "description": "Acceso prohibido (sin permisos generales o intentando acceder a una persona de otro sector sin ser Residente)",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "error": {
                                                "type": "string",
                                                "example": "No tiene permisos para acceder a la información de personal de otro sector."
                                            }
                                        }
                                    }
                                }
                            }
                        },
                        "404": {
                            "description": "Persona no encontrada",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "error": {"type": "string", "example": "Persona no encontrada"}
                                        }
                                    }
                                }
                            }
                        }
                    }
                },
                "put": {
                                    "tags": ["Personal"],
                                    "summary": "Actualizar los datos de un miembro del personal",
                                    "parameters": [
                                        {
                                            "name": "person_id",
                                            "in": "path",
                                            "required": True,
                                            "schema": {"type": "integer"},
                                            "description": "ID del miembro del personal a modificar"
                                        }
                                    ],
                                    "requestBody": {
                                        "required": False,
                                        "content": {
                                            "application/json": {
                                                "schema": {
                                                    "type": "object",
                                                    "properties": {
                                                        "dni": {"type": "string", "example": "38123456"},
                                                        "nombre": {"type": "string", "example": "Juan"},
                                                        "apellido": {"type": "string", "example": "Pérez"},
                                                        "tipo_personal_id": {"type": "integer", "example": 1},
                                                        "sector_id": {"type": "integer", "nullable": True, "example": 3},
                                                        "tipo_menu_id": {"type": "integer", "nullable": True, "example": 2},
                                                        "activo": {"type": "boolean", "example": True}
                                                    }
                                                }
                                            }
                                        }
                                    },
                                    "responses": {
                                        "200": {
                                            "description": "Personal actualizado exitosamente",
                                            "content": {
                                                "application/json": {
                                                    "schema": {
                                                        "type": "object",
                                                        "properties": {
                                                            "id": {"type": "integer", "example": 12},
                                                            "dni": {"type": "string", "example": "38123456"},
                                                            "nombre": {"type": "string", "example": "Juan"},
                                                            "apellido": {"type": "string", "example": "Pérez"},
                                                            "nombre_completo": {"type": "string", "example": "Juan Pérez"},
                                                            "tipo_personal_id": {"type": "integer", "example": 1},
                                                            "tipo_personal": {"type": "string", "nullable": True, "example": "Médico"},
                                                            "sector_id": {"type": "integer", "nullable": True, "example": 3},
                                                            "sector": {"type": "string", "example": "Guardia"},
                                                            "tipo_menu_id": {"type": "integer", "nullable": True, "example": 2},
                                                            "tipo_menu": {"type": "string", "nullable": True, "example": "General"},
                                                            "activo": {"type": "boolean", "example": True}
                                                        }
                                                    }
                                                }
                                            }
                                        },
                                        "400": {
                                            "description": "Datos de entrada inválidos",
                                            "content": {
                                                "application/json": {
                                                    "schema": {
                                                        "type": "object",
                                                        "properties": {
                                                            "error": {"type": "string", "example": "Datos de entrada inválidos"},
                                                            "detalles": {"type": "object"}
                                                        }
                                                    }
                                                }
                                            }
                                        },
                                        "401": {"description": "No autorizado (token no enviado o inválido)"},
                                        "403": {
                                            "description": "Permisos insuficientes (p. ej. Jefe de Servicio intentando modificar un Residente, alguien de otro sector, o cambiar a tipo Residente)",
                                            "content": {
                                                "application/json": {
                                                    "schema": {
                                                        "type": "object",
                                                        "properties": {
                                                            "error": {"type": "string", "example": "Permisos insuficientes"},
                                                            "mensaje": {"type": "string", "example": "Un Jefe de Servicio no puede modificar personas de tipo Residente."}
                                                        }
                                                    }
                                                }
                                            }
                                        },
                                        "404": {
                                            "description": "Persona no encontrada",
                                            "content": {
                                                "application/json": {
                                                    "schema": {
                                                        "type": "object",
                                                        "properties": {
                                                            "error": {"type": "string", "example": "Persona no encontrada"}
                                                        }
                                                    }
                                                }
                                            }
                                        },
                                        "409": {
                                            "description": "Conflicto de datos (DNI ya registrado en otra persona)",
                                            "content": {
                                                "application/json": {
                                                    "schema": {
                                                        "type": "object",
                                                        "properties": {
                                                            "error": {"type": "string", "example": "Conflicto de datos"},
                                                            "detalles": {
                                                                "type": "object",
                                                                "properties": {
                                                                    "DNI": {"type": "string", "example": "El DNI ingresado ya pertenece a otra persona."}
                                                                }
                                                            }
                                                        }
                                                    }
                                                }
                                            }
                                        }
                                    }
                                },
                         "delete": {
                                            "tags": ["Personal"],
                                            "summary": "Eliminar o desactivar físicamente/lógicamente un miembro del personal",
                                            "parameters": [
                                                {
                                                    "name": "person_id",
                                                    "in": "path",
                                                    "required": True,
                                                    "schema": {"type": "integer"},
                                                    "description": "ID del miembro del personal a eliminar o desactivar"
                                                }
                                            ],
                                            "responses": {
                                                "200": {
                                                    "description": "Personal eliminado o desactivado correctamente",
                                                    "content": {
                                                        "application/json": {
                                                            "schema": {
                                                                "type": "object",
                                                                "properties": {
                                                                    "mensaje": {
                                                                        "type": "string",
                                                                        "example": "El personal fue desactivado correctamente."
                                                                    },
                                                                    "accion": {
                                                                        "type": "string",
                                                                        "example": "desactivado"
                                                                    }
                                                                }
                                                            }
                                                        }
                                                    }
                                                },
                                                "401": {"description": "No autorizado (token no enviado o inválido)"},
                                                "403": {
                                                    "description": "Permisos insuficientes (p. ej. Jefe de Servicio intentando eliminar un Residente o personal de otro sector)",
                                                    "content": {
                                                        "application/json": {
                                                            "schema": {
                                                                "type": "object",
                                                                "properties": {
                                                                    "error": {"type": "string", "example": "Permisos insuficientes"},
                                                                    "mensaje": {
                                                                        "type": "string",
                                                                        "example": "Un Jefe de Servicio no puede eliminar personas de tipo Residente."
                                                                    }
                                                                }
                                                            }
                                                        }
                                                    }
                                                },
                                                "404": {
                                                    "description": "Recurso no encontrado",
                                                    "content": {
                                                        "application/json": {
                                                            "schema": {
                                                                "type": "object",
                                                                "properties": {
                                                                    "error": {"type": "string", "example": "Recurso no encontrado"},
                                                                    "mensaje": {"type": "string", "example": "La persona solicitada no existe."}
                                                                }
                                                            }
                                                        }
                                                    }
                                                }
                                            }
                                        },
            },
             "/api/v1/sectors": {
                "get": {
                    "tags": ["Sectores y datos generales"],
                    "summary": "Listar sectores",
                    "parameters": [
                        {
                            "name": "estado",
                            "in": "query",
                            "required": False,
                            "schema": {"type": "string", "enum": ["activo", "todos"], "default": "activo"},
                            "description": "Filtra por estado. Por defecto solo sectores activos."
                        },
                        {
                            "name": "page",
                            "in": "query",
                            "required": False,
                            "schema": {"type": "integer", "minimum": 1, "default": 1},
                            "description": "Número de página. El tamaño de página sale de los ajustes del sistema (máximo 25)."
                        },
                        {
                            "name": "per_page",
                            "in": "query",
                            "required": False,
                            "schema": {"type": "integer", "minimum": 1, "maximum": 100},
                            "description": "Cantidad de ítems por página. Entre 1 y 100. Si no se envía, se usa el valor de Ajustes con tope 25."
                        }
                    ],
                    "responses": {
                        "200": {
                            "description": "Lista de sectores obtenida correctamente",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "data": {
                                                "type": "array",
                                                "items": {
                                                    "type": "object",
                                                    "properties": {
                                                        "id": {"type": "integer", "example": 1},
                                                        "nombre": {"type": "string", "example": "Guardia"},
                                                        "descripcion": {"type": "string", "example": "Sector de guardia"},
                                                        "estado": {"type": "string", "enum": ["activo", "inactivo"], "example": "activo"}
                                                    }
                                                }
                                            },
                                            "pagination": {
                                                "type": "object",
                                                "properties": {
                                                    "page": {"type": "integer", "example": 1},
                                                    "per_page": {"type": "integer", "example": 10},
                                                    "total": {"type": "integer", "example": 42},
                                                    "total_pages": {"type": "integer", "example": 5}
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                        },
                        "400": {
                            "description": "Parámetro 'estado' o 'per_page' inválido",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "error": {"type": "string", "example": "Error de validación"},
                                            "mensaje": {"type": "string", "example": "El parámetro 'estado' debe ser 'activo' o 'todos'."}
                                        }
                                    }
                                }
                            }
                        },
                        "401": {"description": "No autorizado (token no enviado o inválido)"},
                        "403": {"description": "Acceso prohibido (rol sin permiso, p. ej. Jefe de Servicio)"}
                    }
                }
            },
            "/api/v1/sectors/{sector_id}": {
                "get": {
                    "tags": ["Sectores y datos generales"],
                    "summary": "Obtener el detalle de un sector por su ID (incluye inactivos)",
                    "parameters": [
                        {
                            "name": "sector_id",
                            "in": "path",
                            "required": True,
                            "schema": {"type": "integer"},
                            "description": "ID del sector a consultar"
                        }
                    ],
                    "responses": {
                        "200": {
                            "description": "Detalles del sector obtenidos correctamente",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "data": {
                                                "type": "object",
                                                "properties": {
                                                    "id": {"type": "integer", "example": 1},
                                                    "nombre": {"type": "string", "example": "Guardia"},
                                                    "descripcion": {"type": "string", "example": "Sector de guardia"},
                                                    "estado": {"type": "string", "enum": ["activo", "inactivo"], "example": "activo"},
                                                    "creado": {"type": "string", "format": "date-time", "nullable": True, "example": "2026-10-01T10:30:00"},
                                                    "modificado": {"type": "string", "format": "date-time", "nullable": True, "example": "2026-10-05T14:00:00"}
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                        },
                        "401": {"description": "No autorizado (token no enviado o inválido)"},
                        "403": {"description": "Acceso prohibido (rol sin permiso, p. ej. Jefe de Servicio)"},
                        "404": {
                            "description": "Sector no encontrado",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "error": {"type": "string", "example": "Recurso no encontrado"},
                                            "mensaje": {"type": "string", "example": "No existe un sector con ID 99."}
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            },

            "/api/v1/sectores/{sector_id}/personal": {
                "get": {
                    "tags": ["Personal"],
                    "summary": "Listar el personal activo perteneciente a un sector específico",
                    "parameters": [
                        {
                            "name": "sector_id",
                            "in": "path",
                            "required": True,
                            "schema": {"type": "integer"},
                            "description": "ID del sector a consultar"
                        },
                        {
                            "name": "pagina",
                            "in": "query",
                            "required": False,
                            "schema": {"type": "integer", "default": 1},
                            "description": "Número de página para la paginación"
                        }
                    ],
                    "responses": {
                        "200": {
                            "description": "Lista paginada de personal del sector obtenida exitosamente",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "sector_id": {"type": "integer", "example": 3},
                                            "sector_nombre": {"type": "string", "example": "Guardia"},
                                            "pagina_actual": {"type": "integer", "example": 1},
                                            "por_pagina": {"type": "integer", "example": 10},
                                            "total": {"type": "integer", "example": 25},
                                            "personal": {
                                                "type": "array",
                                                "items": {
                                                    "type": "object",
                                                    "properties": {
                                                        "id": {"type": "integer", "example": 12},
                                                        "dni": {"type": "string", "example": "38123456"},
                                                        "nombre": {"type": "string", "example": "Juan"},
                                                        "apellido": {"type": "string", "example": "Pérez"},
                                                        "nombre_completo": {"type": "string", "example": "Juan Pérez"},
                                                        "tipo_personal_id": {"type": "integer", "nullable": True, "example": 1},
                                                        "tipo_personal": {"type": "string", "nullable": True, "example": "Médico"},
                                                        "sector_id": {"type": "integer", "nullable": True, "example": 3},
                                                        "sector": {"type": "string", "nullable": True, "example": "Guardia"},
                                                        "tipo_menu_id": {"type": "integer", "nullable": True, "example": 2},
                                                        "tipo_menu": {"type": "string", "nullable": True, "example": "General"},
                                                        "activo": {"type": "boolean", "example": True}
                                                    }
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                        },
                        "400": {
                            "description": "Error de validación en la fecha ingresada",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "error": {"type": "string", "example": "Error de validación"},
                                            "mensaje": {"type": "string", "example": "El formato de la fecha debe ser YYYY-MM-DD."}
                                        }
                                    }
                                }
                            }
                        },
                        "401": {"description": "No autorizado (token no enviado o inválido)"},
                        "403": {
                            "description": "Permisos insuficientes (rol no permitido o Jefe de Servicio intentando listar otro sector)",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "error": {"type": "string", "example": "Permisos insuficientes"},
                                            "mensaje": {"type": "string", "example": "Un Jefe de Servicio solo puede listar el personal perteneciente a su propio sector."}
                                        }
                                    }
                                }
                            }
                        },
                        "404": {
                            "description": "Sector no encontrado",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "error": {"type": "string", "example": "Recurso no encontrado"},
                                            "mensaje": {"type": "string", "example": "El sector con ID 3 no existe."}
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/api/v1/authorized-meals": {
                "get": {
                    "tags": ["Comidas autorizadas"],
                    "summary": "Consultar las comidas autorizadas filtradas por distintos criterios",
                    "parameters": [
                        {
                            "name": "fecha",
                            "in": "query",
                            "required": False,
                            "schema": {"type": "string", "format": "date"},
                            "description": "Fecha a consultar en formato YYYY-MM-DD. No se combina con el rango fecha_desde/fecha_hasta."
                        },
                        {
                            "name": "dni",
                            "in": "query",
                            "required": False,
                            "schema": {"type": "string"},
                            "description": "DNI de la persona"
                        },
                        {
                            "name": "nombre",
                            "in": "query",
                            "required": False,
                            "schema": {"type": "string"},
                            "description": "Nombre o apellido de la persona"
                        },
                        {
                            "name": "sector",
                            "in": "query",
                            "required": False,
                            "schema": {"type": "integer"},
                            "description": "ID del sector a filtrar"
                        },
                        {
                            "name": "tipo_comida",
                            "in": "query",
                            "required": False,
                            "schema": {"type": "string"},
                            "description": "Tipo de comida (p. ej. Almuerzo, Cena)"
                        },
                        {
                            "name": "tipo_menu_id",
                            "in": "query",
                            "required": False,
                            "schema": {"type": "integer"},
                            "description": "ID del tipo de menú (ver GET /api/v1/menu-types)"
                        },
                        {
                            "name": "condicion",
                            "in": "query",
                            "required": False,
                            "schema": {"type": "string"},
                            "description": "Condición de la solicitud (p. ej. Regular, Excepción). No distingue mayúsculas, pero sí acentos."
                        },
                        {
                            "name": "formato",
                            "in": "query",
                            "required": False,
                            "schema": {"type": "string", "enum": ["json", "csv"]},
                            "description": "Con csv devuelve el listado completo, sin paginación, como archivo CSV: una fila por persona (y sector) con apellido y nombre, DNI, sector, desayuno, almuerzo, merienda, cena (cantidad de comidas autorizadas en el rango) y tipo de menú. Solo Servicio de Alimentación; exige fecha_desde y fecha_hasta. Aplica los filtros dni, nombre, sector, tipo_comida, tipo_menu_id y condicion."
                        },
                        {
                            "name": "fecha_desde",
                            "in": "query",
                            "required": False,
                            "schema": {"type": "string", "format": "date"},
                            "description": "Inicio del rango (YYYY-MM-DD), inclusive. Obligatorio con formato=csv. En el listado JSON se envía junto con fecha_hasta."
                        },
                        {
                            "name": "fecha_hasta",
                            "in": "query",
                            "required": False,
                            "schema": {"type": "string", "format": "date"},
                            "description": "Fin del rango (YYYY-MM-DD), inclusive; no puede ser anterior a fecha_desde. Obligatorio con formato=csv. En el listado JSON se envía junto con fecha_desde."
                        }
                    ],
                    "responses": {
                        "200": {
                            "description": "Lista de comidas autorizadas obtenida con éxito. Con formato=csv se descarga como archivo CSV (text/csv)",
                            "content": {
                                "text/csv": {
                                    "schema": {"type": "string"}
                                },
                                "application/json": {
                                    "schema": {
                                        "type": "array",
                                        "items": {
                                            "type": "object",
                                            "properties": {
                                                "detalle_id": {"type": "integer", "example": 101},
                                                "pedido_id": {"type": "integer", "example": 45},
                                                "fecha": {"type": "string", "format": "date", "example": "2026-10-11"},
                                                "persona": {
                                                    "type": "object",
                                                    "properties": {
                                                        "id": {"type": "integer", "example": 12},
                                                        "dni": {"type": "string", "example": "38123456"},
                                                        "nombre_completo": {"type": "string", "example": "Juan Pérez"},
                                                        "sector": {"type": "string", "example": "Guardia"}
                                                    }
                                                },
                                                "comida": {
                                                    "type": "object",
                                                    "properties": {
                                                        "tipo_comida": {"type": "string", "example": "Almuerzo"},
                                                        "tipo_menu": {"type": "string", "example": "General"},
                                                        "condicion": {"type": "string", "example": "Regular"}
                                                    }
                                                },
                                                "entregado": {"type": "boolean", "example": False}
                                            }
                                        }
                                    }
                                }
                            }
                        },
                        "400": {
                            "description": "Error en los parámetros enviados: fecha, sector, tipo de menú o tipo de comida inválidos; rango de fechas incompleto, invertido o combinado con fecha; ningún filtro. Con formato=csv: falta el rango de fechas o el formato no es csv/json",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "error": {"type": "string", "example": "Formato de fecha inválido."}
                                        }
                                    }
                                }
                            }
                        },
                        "401": {"description": "No autorizado (token no enviado o inválido)"},
                        "403": {"description": "Acceso prohibido (falta de permisos). Con formato=csv, solo Servicio de Alimentación"}
                    }
                }
            },
            "/api/v1/authorized-meals/{person_id}": {
                "get": {
                    "tags": ["Comidas autorizadas"],
                    "summary": "Consultar las comidas autorizadas para una persona específica en una fecha determinada",
                    "parameters": [
                        {
                            "name": "person_id",
                            "in": "path",
                            "required": True,
                            "schema": {"type": "integer"},
                            "description": "ID del miembro del personal a consultar"
                        },
                        {
                            "name": "fecha",
                            "in": "query",
                            "required": False,
                            "schema": {"type": "string", "format": "date"},
                            "description": "Fecha a consultar en formato YYYY-MM-DD (por defecto la fecha actual)"
                        }
                    ],
                    "responses": {
                        "200": {
                            "description": "Comidas autorizadas de la persona obtenidas con éxito",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "fecha": {"type": "string", "format": "date", "example": "2026-10-11"},
                                            "persona": {
                                                "type": "object",
                                                "properties": {
                                                    "id": {"type": "integer", "example": 12},
                                                    "dni": {"type": "string", "example": "38123456"},
                                                    "nombre_completo": {"type": "string", "example": "Juan Pérez"},
                                                    "sector": {"type": "string", "example": "Guardia"}
                                                }
                                            },
                                            "comidas_autorizadas": {
                                                "type": "array",
                                                "items": {
                                                    "type": "object",
                                                    "properties": {
                                                        "detalle_id": {"type": "integer", "example": 101},
                                                        "pedido_id": {"type": "integer", "example": 45},
                                                        "tipo_comida": {"type": "string", "example": "Almuerzo"},
                                                        "tipo_menu": {"type": "string", "example": "General"},
                                                        "condicion": {"type": "string", "example": "Regular"},
                                                        "entregado": {"type": "boolean", "example": False}
                                                    }
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                        },
                        "400": {
                            "description": "Error en el formato de la fecha u otros parámetros",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "error": {"type": "string", "example": "Formato de fecha inválido."}
                                        }
                                    }
                                }
                            }
                        },
                        "401": {"description": "No autorizado (token no enviado o inválido)"},
                        "403": {"description": "Acceso prohibido (falta de permisos)"},
                        "404": {
                            "description": "Persona no encontrada",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "error": {"type": "string", "example": "Persona con ID 12 no encontrada"}
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/api/v1/menu-types": {
                "get": {
                    "tags": ["Sectores y datos generales"],
                    "summary": "Obtener el listado de todos los tipos de menú disponibles",
                    "responses": {
                        "200": {
                            "description": "Lista de tipos de menú obtenida con éxito",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "array",
                                        "items": {
                                            "type": "object",
                                            "properties": {
                                                "id": {"type": "integer", "example": 1},
                                                "nombre": {"type": "string", "example": "General"}
                                            }
                                        }
                                    }
                                }
                            }
                        },
                        "401": {"description": "No autorizado (token no enviado o inválido)"}
                    }
                }
            },
            "/api/v1/configuration": {
                "get": {
                    "tags": ["Sectores y datos generales"],
                    "summary": "Consultar los parámetros generales del sistema",
                    "security": [],
                    "description": "Endpoint público. Siempre responde 200, incluso en mantenimiento. Si no existe configuración guardada se devuelven valores por defecto. Las horas están en formato HH:MM 24h. Cada franja incluye la hora de inicio y NO incluye la de fin: inicio <= hora < fin. horario_corte es la hora límite del día anterior para pedidos del día siguiente.",
                    "responses": {
                        "200": {
                            "description": "Parámetros generales obtenidos con éxito",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "items_por_pagina": {"type": "integer", "example": 25, "description": "Cantidad de ítems por página en listados"},
                                            "sitio_deshabilitado": {"type": "boolean", "example": False, "description": "Indica si el sitio está en modo mantenimiento"},
                                            "mensaje_mantenimiento": {"type": "string", "example": "El sitio se encuentra en mantenimiento. Por favor, vuelva más tarde.", "description": "Mensaje mostrado a usuarios cuando el sitio está deshabilitado"},
                                            "horarios_comidas": {
                                                "type": "object",
                                                "description": "Franjas horarias de comidas. Cada franja incluye inicio y excluye fin: inicio <= hora < fin, formato HH:MM",
                                                "properties": {
                                                    "desayuno": {
                                                        "type": "object",
                                                        "properties": {
                                                            "inicio": {"type": "string", "example": "07:00"},
                                                            "fin": {"type": "string", "example": "09:00"}
                                                        }
                                                    },
                                                    "almuerzo": {
                                                        "type": "object",
                                                        "properties": {
                                                            "inicio": {"type": "string", "example": "12:00"},
                                                            "fin": {"type": "string", "example": "14:00"}
                                                        }
                                                    },
                                                    "merienda": {
                                                        "type": "object",
                                                        "properties": {
                                                            "inicio": {"type": "string", "example": "16:00"},
                                                            "fin": {"type": "string", "example": "17:30"}
                                                        }
                                                    },
                                                    "cena": {
                                                        "type": "object",
                                                        "properties": {
                                                            "inicio": {"type": "string", "example": "20:00"},
                                                            "fin": {"type": "string", "example": "21:30"}
                                                        }
                                                    }
                                                }
                                            },
                                            "horario_corte": {"type": "string", "example": "18:00", "description": "Hora límite del día anterior para pedidos del día siguiente. Formato HH:MM"}
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/api/v1/personal-types": {
                "get": {
                    "tags": ["Sectores y datos generales"],
                    "summary": "Obtener el listado de todos los tipos de personal disponibles",
                    "responses": {
                        "200": {
                            "description": "Lista de tipos de personal obtenida con éxito",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "array",
                                        "items": {
                                            "type": "object",
                                            "properties": {
                                                "id": {"type": "integer", "example": 1},
                                                "nombre": {"type": "string", "example": "Médico"}
                                            }
                                        }
                                    }
                                }
                            }
                        },
                        "401": {"description": "No autorizado (token no enviado o inválido)"}
                    }
                }
            },
            "/api/v1/personnel-types": {
                "get": {
                    "tags": ["Sectores y datos generales"],
                    "summary": "Obtener el listado de todos los tipos de personal disponibles",
                    "responses": {
                        "200": {
                            "description": "Lista de tipos de personal obtenida con éxito",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "array",
                                        "items": {
                                            "type": "object",
                                            "properties": {
                                                "id": {"type": "integer", "example": 1},
                                                "nombre": {"type": "string", "example": "Médico"}
                                            }
                                        }
                                    }
                                }
                            }
                        },
                        "401": {"description": "No autorizado (token no enviado o inválido)"}
                    }
                }
            },
            "/api/v1/resident-lunches": {
                "post": {
                    "tags": ["Autorizaciones (Servicio de Alimentación)"],
                    "summary": "Generar los almuerzos autorizados de los residentes (Servicio de Alimentación)",
                    "description": "Genera una solicitud de almuerzo ya autorizada por cada Residente activo y cada fecha del rango, en el pedido de esa fecha del sector Residentes (si el pedido ya existe, solo agrega los residentes que faltan). No consume cupos. Omite, con el motivo, a quienes ya tienen almuerzo ese día en otro sector o ya generado. Registra el usuario, la fecha y la hora de la operación. Todo se guarda en una sola transacción.",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "fecha_desde": {
                                            "type": "string",
                                            "format": "date",
                                            "description": "Primer día (AAAA-MM-DD). No puede ser una fecha pasada",
                                            "example": "2026-11-16"
                                        },
                                        "fecha_hasta": {
                                            "type": "string",
                                            "format": "date",
                                            "description": "Opcional. Último día del rango; si se omite se genera solo fecha_desde",
                                            "example": "2026-11-17"
                                        },
                                        "excluir_person_ids": {
                                            "type": "array",
                                            "items": {"type": "integer"},
                                            "description": "Opcional. person_id de los residentes a excluir",
                                            "example": [4]
                                        }
                                    },
                                    "required": ["fecha_desde"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {"description": "No se generó ningún almuerzo (por ejemplo, ya estaban generados). Devuelve la lista de omitidos con el motivo"},
                        "201": {
                            "description": "Almuerzos generados. Devuelve sector_id, fecha_desde, fecha_hasta, la cantidad generada y la lista de omitidos (person_id, apellido, nombre, fecha y motivo)",
                            "content": {
                                "application/json": {
                                    "example": {
                                        "status": "success",
                                        "data": {
                                            "sector_id": 3,
                                            "fecha_desde": "2026-11-16",
                                            "fecha_hasta": "2026-11-17",
                                            "generados": 3,
                                            "omitidos": [
                                                {"person_id": 4, "apellido": "Fernández", "nombre": "Carlos", "fecha": "2026-11-17", "motivo": "Ya tiene almuerzo en el sector Sector 1."}
                                            ]
                                        }
                                    }
                                }
                            }
                        },
                        "400": {"description": "Body vacío, fechas inválidas o pasadas, rango invertido, excluir_person_ids mal formado, o no existe el sector Residentes (o está inactivo)"},
                        "401": {"description": "Falta el token o es inválido"},
                        "403": {"description": "Rol sin permiso (solo Servicio de Alimentación)"},
                        "409": {"description": "Un residente ya tiene almuerzo en esa fecha y otro pedido lo registró al mismo tiempo (conflicto de unicidad)"},
                        "500": {"description": "Error al guardar los almuerzos en la base de datos"},
                    }
                }
            },
            "/api/v1/summaries/requests": {
                "get": {
                    "tags": ["Resúmenes"],
                    "summary": "Resumen de comidas pedidas (Servicio de Alimentación; Jefe de Servicio limitado a su sector)",
                    "parameters": [
                        {"name": "fecha_desde", "in": "query", "required": False, "schema": {"type": "string", "format": "date"}},
                        {"name": "fecha_hasta", "in": "query", "required": False, "schema": {"type": "string", "format": "date"}},
                        {"name": "sector_id", "in": "query", "required": False, "schema": {"type": "integer"},
                         "description": "Ignorado si quien consulta es Jefe de Servicio: se usa su propio sector."},
                        {"name": "tipo_comida", "in": "query", "required": False,
                         "schema": {"type": "string", "enum": ["desayuno", "almuerzo", "merienda", "cena"]}},
                        {"name": "tipo_menu_id", "in": "query", "required": False, "schema": {"type": "integer"}},
                        {"name": "estado", "in": "query", "required": False,
                         "schema": {"type": "string", "enum": ["confirmado", "autorizado", "rechazado"]},
                         "description": "Estado del pedido al que pertenecen las comidas."},
                        {"name": "condicion", "in": "query", "required": False,
                         "schema": {"type": "string", "enum": ["regular", "excepcion", "todas"]},
                         "description": "Filtra por condición de la solicitud. Los almuerzos de residentes no son Regular ni Excepción: solo aparecen con todas (o sin el filtro)."},
                        {"name": "formato", "in": "query", "required": False,
                         "schema": {"type": "string", "enum": ["json", "csv"]},
                         "description": "Con csv devuelve el mismo resultado como archivo CSV (UTF-8, separador coma, mismos totales y agrupamientos que el JSON). Exige fecha_desde y fecha_hasta, y rol Servicio de Alimentación."},
                        {"name": "agrupar_por", "in": "query", "required": False, "schema": {"type": "string"},
                         "description": "Lista separada por comas: dia | semana | mes (solo uno), sector, comida, tipo_menu, condicion. Ej: semana,comida"}
                    ],
                    "responses": {
                        "200": {"description": "Totales de comidas pedidas (total, regulares, excepciones y residentes), agrupados según agrupar_por. Con formato=csv se descarga como archivo CSV (text/csv)"},
                        "400": {"description": "Filtros inválidos, o Jefe de Servicio sin sector asignado. Con formato=csv: falta el rango de fechas o formato distinto de csv/json."},
                        "401": {"description": "Token ausente o inválido"},
                        "403": {"description": "Rol sin permiso (por ejemplo, Sector Comedor). Con formato=csv, solo Servicio de Alimentación"}
                    }
                }
            },
            "/api/v1/summaries/authorizations": {
                "get": {
                    "tags": ["Resúmenes"],
                    "summary": "Resumen de comidas pedidas vs. autorizadas, con la diferencia (Servicio de Alimentación)",
                    "parameters": [
                        {"name": "fecha_desde", "in": "query", "required": False, "schema": {"type": "string", "format": "date"}},
                        {"name": "fecha_hasta", "in": "query", "required": False, "schema": {"type": "string", "format": "date"}},
                        {"name": "sector_id", "in": "query", "required": False, "schema": {"type": "integer"}},
                        {"name": "tipo_comida", "in": "query", "required": False,
                         "schema": {"type": "string", "enum": ["desayuno", "almuerzo", "merienda", "cena"]}},
                        {"name": "tipo_menu_id", "in": "query", "required": False, "schema": {"type": "integer"}},
                        {"name": "estado", "in": "query", "required": False,
                         "schema": {"type": "string", "enum": ["confirmado", "autorizado", "rechazado"]},
                         "description": "Estado del pedido al que pertenecen las comidas."},
                        {"name": "condicion", "in": "query", "required": False,
                         "schema": {"type": "string", "enum": ["regular", "excepcion", "todas"]},
                         "description": "Filtra por condición de la solicitud. Los almuerzos de residentes no son Regular ni Excepción: solo aparecen con todas (o sin el filtro)."},
                        {"name": "formato", "in": "query", "required": False,
                         "schema": {"type": "string", "enum": ["json", "csv"]},
                         "description": "Con csv devuelve el mismo resultado como archivo CSV (UTF-8, separador coma, mismos totales y agrupamientos que el JSON). Exige fecha_desde y fecha_hasta, y rol Servicio de Alimentación."},
                        {"name": "agrupar_por", "in": "query", "required": False, "schema": {"type": "string"},
                         "description": "Lista separada por comas: dia | semana | mes (solo uno), sector, comida, tipo_menu, condicion. Ej: semana,comida"},
                        {"name": "medidas", "in": "query", "required": False, "schema": {"type": "string"},
                         "description": "Lista separada por comas con las columnas a incluir en el CSV: pedidas, autorizadas, diferencia, regulares, excepciones, residentes. Ej: pedidas,autorizadas. Sin el parámetro se exportan todas. No modifica el JSON, que siempre trae todas las medidas."}
                    ],
                    "responses": {
                        "200": {"description": "Totales pedidas, autorizadas y diferencia, con el desglose en regulares, excepciones y residentes, agrupados según agrupar_por. Con formato=csv se descarga como archivo CSV (text/csv)"},
                        "400": {"description": "Filtros, condición o agrupamiento inválidos. Con formato=csv: falta el rango de fechas o formato distinto de csv/json."},
                        "401": {"description": "Token ausente o inválido"},
                        "403": {"description": "Rol sin permiso (solo Servicio de Alimentación)"}
                    }
                }
            },
            "/api/v1/summaries/deliveries": {
                "get": {
                    "tags": ["Resúmenes"],
                    "summary": "Resumen de comidas autorizadas vs. entregadas, con la diferencia (Servicio de Alimentación)",
                    "parameters": [
                        {"name": "fecha_desde", "in": "query", "required": False, "schema": {"type": "string", "format": "date"}},
                        {"name": "fecha_hasta", "in": "query", "required": False, "schema": {"type": "string", "format": "date"}},
                        {"name": "sector_id", "in": "query", "required": False, "schema": {"type": "integer"}},
                        {"name": "tipo_comida", "in": "query", "required": False,
                         "schema": {"type": "string", "enum": ["desayuno", "almuerzo", "merienda", "cena"]}},
                        {"name": "tipo_menu_id", "in": "query", "required": False, "schema": {"type": "integer"}},
                        {"name": "estado", "in": "query", "required": False,
                         "schema": {"type": "string", "enum": ["confirmado", "autorizado", "rechazado"]},
                         "description": "Estado del pedido al que pertenecen las comidas."},
                        {"name": "condicion", "in": "query", "required": False,
                         "schema": {"type": "string", "enum": ["regular", "excepcion", "todas"]},
                         "description": "Filtra por condición de la solicitud. Los almuerzos de residentes no son Regular ni Excepción: solo aparecen con todas (o sin el filtro)."},
                        {"name": "formato", "in": "query", "required": False,
                         "schema": {"type": "string", "enum": ["json", "csv"]},
                         "description": "Con csv devuelve el mismo resultado como archivo CSV (UTF-8, separador coma, mismos totales y agrupamientos que el JSON). Exige fecha_desde y fecha_hasta, y rol Servicio de Alimentación."},
                        {"name": "agrupar_por", "in": "query", "required": False, "schema": {"type": "string"},
                         "description": "Lista separada por comas: dia | semana | mes (solo uno), sector, comida, tipo_menu, condicion. Ej: semana,comida"}
                    ],
                    "responses": {
                        "200": {"description": "Totales autorizadas, entregadas y diferencia, con el desglose en regulares, excepciones y residentes, agrupados según agrupar_por. Con formato=csv se descarga como archivo CSV (text/csv)"},
                        "400": {"description": "Filtros, condición o agrupamiento inválidos. Con formato=csv: falta el rango de fechas o formato distinto de csv/json."},
                        "401": {"description": "Token ausente o inválido"},
                        "403": {"description": "Rol sin permiso (solo Servicio de Alimentación)"}
                    }
                }
            },
            "/api/v1/deliveries": {
                "get": {
                    "tags": ["Entregas"],
                    "summary": "Listar entregas registradas",
                    "description": "Permite listar las entregas aplicando paginación y filtros opcionales por fecha y tipo de comida.",
                    "parameters": [
                        {"name": "Fecha", "in": "query", "required": False, "schema": {"type": "string", "format": "date"}, "example": "2026-10-15"},
                        {"name": "Tipo_comida", "in": "query", "required": False, "schema": {"type": "string"}, "example": "Almuerzo"},
                        {"name": "page", "in": "query", "required": False, "schema": {"type": "integer", "default": 1}},
                        {"name": "per_page", "in": "query", "required": False, "schema": {"type": "integer", "default": 10}}
                    ],
                    "responses": {
                        "200": {"description": "Listado obtenido de forma exitosa"},
                        "400": {"description": "Parámetros inválidos (page o fecha)"},
                        "401": {"description": "Token inválido o expirado"},
                        "403": {"description": "Sin permisos suficientes"}
                    }
                },
                "post": {
                    "tags": ["Entregas"],
                    "summary": "Registrar una nueva entrega múltiple",
                    "description": "Registra el retiro de raciones para una o varias personas a la vez. Fecha, hora y operador se completan automáticamente en el servidor.",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "person_ids": {
                                            "type": "array",
                                            "items": {"type": "integer"},
                                            "example": [1, 2, 3]
                                        },
                                        "tipo_comida": {"type": "string", "example": "Almuerzo"},
                                        "responsable_id": {"type": "integer", "example": 1},
                                        "tipo_menu_id": {"type": "integer", "example": 2, "description": "Opcional. Debe coincidir con el menú autorizado de cada persona"}
                                    },
                                    "required": ["person_ids", "tipo_comida", "responsable_id"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "201": {"description": "Entrega registrada exitosamente"},
                        "400": {"description": "Alguna persona no posee una autorización vigente para la comida u hoy"},
                        "401": {"description": "Token inválido o ausente"},
                        "409": {"description": "Conflicto: la comida de alguna de las personas indicadas ya fue entregada"}
                    }
                }
            },
            "/api/v1/deliveries/{delivery_id}": {
                "get": {
                    "tags": ["Entregas"],
                    "summary": "Obtener el detalle de una entrega",
                    "parameters": [
                        {
                            "name": "delivery_id",
                            "in": "path",
                            "required": True,
                            "schema": {"type": "integer"},
                            "example": 1
                        }
                    ],
                    "responses": {
                        "200": {"description": "Detalle de la entrega devuelto con éxito"},
                        "401": {"description": "Token inválido"},
                        "404": {"description": "La entrega especificada no existe"}
                    }
                }
            },
            "/api/v1/deliveries/summary": {
                "get": {
                    "tags": ["Entregas"],
                    "summary": "Obtener el resumen de totales autorizados vs entregados",
                    "description": "Permite consultar el total acumulado de raciones autorizadas por alimentación frente a las raciones retiradas en comedor.",
                    "parameters": [
                        {"name": "fecha", "in": "query", "required": False, "schema": {"type": "string", "format": "date"}, "example": "2026-10-15"},
                        {"name": "tipo_comida", "in": "query", "required": False, "schema": {"type": "string"}, "example": "Almuerzo"}
                    ],
                    "responses": {
                        "200": {"description": "Resumen consolidado generado exitosamente"},
                        "400": {"description": "Fecha inválida (formato AAAA-MM-DD)"},            
                        "401": {"description": "Token inválido o ausente"},
                        "403": {"description": "Permisos insuficientes para acceder a reportes"}
                    }
                }
            },
        }
    })
# endregion - Swagger Spec
