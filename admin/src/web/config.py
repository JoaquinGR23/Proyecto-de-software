from os import environ

class Config:
    """Configuración base para la aplicación Flask."""
    TESTING = False
    SECRET_KEY = "secret_key"
    SESSION_TYPE = "filesystem"
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_size": 10, 
        "pool_recycle": 60, 
        "pool_pre_ping": True
    }

class ProductionConfig(Config):
    """Configuración de producción para la aplicación Flask."""
    SQLALCHEMY_ENGINES = {"default": environ.get("URL") or environ.get("DATABASE_URL")}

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