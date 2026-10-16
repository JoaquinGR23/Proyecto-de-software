
from flask import Flask
from flask  import render_template, redirect, url_for
from flask_session import Session
from src.core import database
from src.core.bcrypt import bcrypt

from src.web.config import config
from src.web.handlers import error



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



session = Session()
def create_app(env="development", static_folder="../../static"):
    app = Flask(__name__, static_folder=static_folder)
    app.config.from_object(config[env])

    #Inicializo base de datos
    database.init_app(app)
    
    #Inicializo sesión
    session.init_app(app)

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
    app.register_blueprint(auth_bp)
    app.register_blueprint(sectores_bp)
    app.register_blueprint(personal_bp)
    app.register_blueprint(tipos_menu_bp)
    app.register_blueprint(usuarios_api_bp)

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

    @app.route("/")
    def home():
        return redirect(url_for('auth.login'))

    #Register commands
    @app.cli.command("reset-db")
    def reset_db():
        database.reset_db()
   
    @app.cli.command("seed-db")
    def seed_db():
        from src.core import Seeds
        print("Seeding database...")
        Seeds.run()
        print(" Database seeded!")
        

    @app.route("/about")
    def about():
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