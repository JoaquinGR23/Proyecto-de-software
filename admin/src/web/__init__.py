
"""Inicialización de la aplicación Flask principal y registro de blueprints.

Contiene la fábrica create_app con configuración, middleware de mantenimiento API,
validación de sesión activa y registro de manejadores de error.
"""

from flask import Flask
from flask_cors import CORS
from flask import render_template, redirect, url_for
from flask_session import Session
from src.core import database
from src.core.bcrypt import bcrypt

from src.web.config import config, configure_logging
from src.web.handlers import error
from src.web.middleware.mantenimiento import registrar_mantenimiento_middleware
from werkzeug.exceptions import HTTPException


#funciones globales para vistas
from src.core.services.session_service import is_authenticated
from src.core.services.permisos_service import tiene_permiso
from flask_swagger_ui import get_swaggerui_blueprint

# Modelos para que SQLAlchemy arme las relaciones
from src.core.models.ajuste import Ajustes
from src.core.models.cupo import Cupo
from src.core.models.detalle_entrega import DetalleEntrega
from src.core.models.detalle_pedido import DetallePedido
from src.core.models.entrega import Entrega
from src.core.models.pedido import Pedido
from src.core.models.permiso import Permiso
from src.core.models.personal import Personal
from src.core.models.rol import Roles
from src.core.models.rol_permiso import RolPermiso
from src.core.models.sectores import Sectores
from src.core.models.tipo_menu import TipoMenu
from src.core.models.tipo_personal import TipoPersonal
from src.core.models.usuarios import Usuarios

#Blueprints
from src.web.controllers.auth import bp as auth_bp
from src.web.controllers.personal import bp as personal_bp
from src.core.bcrypt import bcrypt
from src.web.controllers.admin import admin_bp
from src.web.controllers.sectores import sectores_bp
from src.web.controllers.tipos_menu import tipos_menu_bp
from src.web.controllers.cupos import cupos_bp
from src.web.controllers.usuarios import usuarios_bp
from src.web.controllers.ajustes import ajustes_bp

from src.web.handlers.api.autenticacion_api import autenticacion_api_bp
from src.web.handlers.api.autorizaciones_api import autorizaciones_api_bp
from src.web.handlers.api.comidas_autorizadas_api import comidas_autorizadas_api_bp
from src.web.handlers.api.cupos_api import cupos_api_bp
from src.web.handlers.api.entregas_api import entregas_api_bp
from src.web.handlers.api.general_api import general_api_bp
from src.web.handlers.api.pedidos_api import pedidos_api_bp
from src.web.handlers.api.personal_api import personal_api_bp
from src.web.handlers.api.resumenes_api import resumenes_api_bp
from src.web.handlers.api.sectores_api import sectores_api_bp
from src.web.handlers.api.usuarios_api import usuarios_api_bp
from src.web.handlers.swagger_api import swagger_api_bp
from src.web.handlers.api.almuerzos_residentes_api import almuerzos_residentes_api_bp


server_session = Session()
def create_app(env="development", static_folder="../../static"):
    """Crea y configura la aplicación Flask.

    Args:
        env: Entorno de configuración a cargar.
        static_folder: Ruta a la carpeta de archivos estáticos.

    Returns:
        Flask: Instancia de aplicación configurada.
    """
    app = Flask(__name__, static_folder=static_folder)
    app.config.from_object(config[env])

    # Logging primero
    configure_logging(app)

    #Inicializo base de datos
    database.init_app(app)
    
    #Inicializo sesión
    server_session.init_app(app)

    #Inicializo Bcrypt
    bcrypt.init_app(app)

    
    #Registro de Blueprints
    app.register_blueprint(autenticacion_api_bp)
    app.register_blueprint(autorizaciones_api_bp)
    app.register_blueprint(comidas_autorizadas_api_bp)
    app.register_blueprint(cupos_api_bp)
    app.register_blueprint(entregas_api_bp)
    app.register_blueprint(general_api_bp)
    app.register_blueprint(pedidos_api_bp)
    app.register_blueprint(personal_api_bp)
    app.register_blueprint(resumenes_api_bp)
    app.register_blueprint(sectores_api_bp)
    app.register_blueprint(swagger_api_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(usuarios_bp)
    app.register_blueprint(ajustes_bp)
    app.register_blueprint(cupos_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(sectores_bp)
    app.register_blueprint(personal_bp)
    app.register_blueprint(tipos_menu_bp)
    app.register_blueprint(usuarios_api_bp)
    app.register_error_handler(HTTPException, error.http_exception)
    app.register_blueprint(almuerzos_residentes_api_bp)
    
    # --- CONFIGURACIÓN GLOBAL DE SWAGGER ---
    SWAGGER_URL = '/docs'  # URL donde vas a entrar a ver los botones
    API_URL = '/api/v1/swagger.json'  # Dónde busca la API el mapa de botones
    
    swaggerui_blueprint = get_swaggerui_blueprint(
        SWAGGER_URL,
        API_URL,
        config={'app_name': "API Hospital"}
    )
    app.register_blueprint(swaggerui_blueprint)
    # ---------------------------------------

    # Middleware de mantenimiento y revalidación de sesión
    registrar_mantenimiento_middleware(app)

    from flask import session as flask_session
    from src.core.Repository.usuarios_repository import obtener_usuario_por_id
    
    CORS(
        app,
        origins=app.config["CORS_ORIGINS"],
        allow_headers=["Content-Type", "Authorization"],
        methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    )

    @app.before_request
    def validar_sesion_activa():
        """Revalida que el usuario de la sesión web siga activo en la BD."""
        from flask import request
        path = request.path
        # Rutas exceptuadas
        if path.startswith('/static/') or path.startswith('/api/') or path.startswith('/docs'):
            return None
        if path.startswith('/auth/'):
            return None
        if path == '/':
            return None
        if not flask_session.get('user_id'):
            return None
        usuario = obtener_usuario_por_id(flask_session.get('user_id'))
        if usuario is None or not usuario.activo:
            # Invalidar sesión
            flask_session.clear()
            return redirect(url_for('auth.login'))

    @app.before_request
    def mantenimiento_api():
        """Devuelve 503 para /api/v1 cuando el sitio está en mantenimiento, con excepciones."""
        from flask import request
        from src.web.handlers.api.errores_api import api_error
        path = request.path
        method = request.method.upper()

        # Solo aplica a /api/v1
        if not path.startswith('/api/v1'):
            return None
        # Excepciones
        if method == 'OPTIONS':
            return None
        if path.startswith('/api/v1/configuration'):
            return None
        if path.startswith('/api/v1/status'):
            return None

        from src.core.Repository.ajuste_repository import obtener_ajustes
        ajustes = obtener_ajustes()
        if ajustes and ajustes.sitio_deshabilitado:
            return api_error(503, ajustes.mensaje_mantenimiento)

    @app.route("/")
    def home():
        """Página de inicio, redirige a login si no está autenticado."""
        return redirect(url_for('auth.login'))

    #Register commands
    @app.cli.command("reset-db")
    def reset_db():
        """Resetea la base de datos."""
        database.reset_db()
    
    @app.cli.command("seed-db")
    def seed_db():
        """Siembra la base de datos con datos iniciales."""
        from src.core import Seeds
        print("Seeding database...")
        Seeds.run()
        print(" Database seeded!")
        

    @app.route("/about")
    def about():
        """Página de información sobre la aplicación."""
        return render_template ('about.html')

    # Register global functions for templates
    app.jinja_env.globals["is_authenticated"] = is_authenticated
    app.jinja_env.globals["tiene_permiso"] = tiene_permiso
    # Register error handlers

    app.register_error_handler(404, error.not_found)
    app.register_error_handler(405, error.method_not_allowed)
    app.register_error_handler(401, error.unauthorized)
    app.register_error_handler(403, error.forbidden)
    app.register_error_handler(500, error.internal_server_error)


    return app