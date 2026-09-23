from src.core.roles import Roles
from src.core.Repository.roles_repository import crear_rol


def run():
    crear_rol(Roles(id=1, nombre="Admin"))