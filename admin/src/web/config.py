from os import environ
import logging
from logging.handlers import RotatingFileHandler
import os
from datetime import timedelta

def _parse_positive_int(env_name: str, default: int) -> int:
    """Parsea un entero positivo desde entorno con fallback y log warning."""
    raw = environ.get(env_name)
    if raw is None:
        return default
    try:
        val = int(raw)
        if val <= 0:
            raise ValueError
        return val
    except ValueError:
        logging.getLogger(__name__).warning(
            "Variable de entorno %s con valor inválido '%s', usando default %s",
            env_name, raw, default
        )
        return default

class Config:
    """Configuración base para la aplicación Flask."""
    TESTING = False
    SECRET_KEY = environ.get("SECRET_KEY", "dev-secret-key-change-in-production")
    SESSION_TYPE = "filesystem"
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_size": 10,
        "pool_recycle": 60,
        "pool_pre_ping": True
    }
    # Logging
    LOG_LEVEL = environ.get("LOG_LEVEL", "INFO")
    LOG_FILE = environ.get("LOG_FILE", "logs/app.log")
    # Manejo de tiempo de vida de sesión y cookies 
    # toma el valor de PERMANENT_SESSION_LIFETIME para determinar la duración de la sesión   
    SESSION_PERMANENT = True
    # Tiempo de vida de la sesión: 2 horas
    PERMANENT_SESSION_LIFETIME = timedelta(hours=2)
    # Seguridad de las cookies de sesión
    # la cookie de sesión solo se enviará a través de HTTPS - ningun script podrá acceder a la cookie de sesión (HttpOnly)
    SESSION_COOKIE_HTTPONLY = True
    # el navegador no enviará la cookie de sesión en solicitudes de terceros (SameSite)
    SESSION_COOKIE_SAMESITE = "Lax"

    # CORS
    CORS_ORIGINS = os.environ.get(
        'CORS_ORIGINS',
        'http://localhost:5173,https://grupo16.proyecto2026.linti.unlp.edu.ar'
    ).split(',')

    # JWT expiración por rol
    JWT_EXP_HOURS = _parse_positive_int('JWT_EXP_HOURS', 2)
    JWT_EXP_HOURS_COMEDOR = _parse_positive_int('JWT_EXP_HOURS_COMEDOR', 10)

    # Google OAuth
    GOOGLE_CLIENT_ID = environ.get(
        'GOOGLE_CLIENT_ID',
        '898089053264-t88iavila2kbptj5s3699h2rsdn1ri3l.apps.googleusercontent.com'
    )


class ProductionConfig(Config):
    """Configuración de producción para la aplicación Flask."""
    SQLALCHEMY_ENGINES = {"default": environ.get("URL") or environ.get("DATABASE_URL")}
    # Seguridad de las cookies de sesión
    SESSION_COOKIE_SECURE = True    


class DevelopmentConfig(Config):
    """Configuración de desarrollo para la aplicación Flask."""
    DB_USER = environ.get("DB_USER") or "postgres"
    DB_PASSWORD = environ.get("DB_PASSWORD") or "postgres"
    DB_HOST = environ.get("DB_HOST") or "localhost"
    DB_PORT = environ.get("DB_PORT") or "5432"
    DB_NAME = environ.get("DB_NAME") or "grupo16"
    DB_SCHEME = "postgresql+psycopg"
    SQLALCHEMY_ENGINES = {
        "default": f"{DB_SCHEME}://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    }


class TestingConfig(Config):
    """Configuración de pruebas para la aplicación Flask."""
    TESTING = True


config = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig
}


def configure_logging(app):
    """Configura el logging de la aplicación: consola + archivo con rotación.

    Crea el directorio de logs si no existe (exist_ok=True). Usa RotatingFileHandler
    con 10MB por archivo y 5 backups. Nivel configurable por LOG_LEVEL (default INFO).
    Loguea warning si SECRET_KEY usa el valor de desarrollo.
    Si falla la creación del archivo, continúa solo con consola.
    """
    log_level = getattr(logging, app.config.get("LOG_LEVEL", "INFO").upper(), logging.INFO)
    log_file = app.config.get("LOG_FILE", "logs/app.log")

    # Formato común
    formatter = logging.Formatter(
        "%(asctime)s %(levelname)s %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    # Handler consola
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.setLevel(log_level)

    # Configurar root logger sin handlers de archivo aún
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    root_logger.handlers.clear()
    root_logger.addHandler(console_handler)

    # Intentar crear directorio y handler de archivo
    file_handler = None
    try:
        log_dir = os.path.dirname(log_file)
        if log_dir and not os.path.exists(log_dir):
            os.makedirs(log_dir, exist_ok=True)
        file_handler = RotatingFileHandler(log_file, maxBytes=10_000_000, backupCount=5, encoding="utf-8")
        file_handler.setFormatter(formatter)
        file_handler.setLevel(log_level)
        root_logger.addHandler(file_handler)
    except OSError as e:
        app.logger.warning("No se pudo crear el handler de archivo de logs %s: %s. Continúa solo con consola.", log_file, e)

    # Logger específico de la app
    app.logger.setLevel(log_level)
    app.logger.info("Logging configurado: nivel=%s archivo=%s", log_level, log_file)

    # Warning si SECRET_KEY usa valor por defecto
    if app.config.get("SECRET_KEY") == "dev-secret-key-change-in-production":
        app.logger.warning(
            "SECRET_KEY no configurada en variable de entorno, "
            "usando valor de desarrollo. Configurar SECRET_KEY en producción."
        )