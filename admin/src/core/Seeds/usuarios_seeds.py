from src.core.models.usuarios import Usuarios
from src.core.Repository.usuarios_repository import crear_usuario

def run():
    usuario1 = crear_usuario(Usuarios(
        email="user@example.com",
        nombre="Jorge",
        apellido="Suarez",
        dni="12345678",
        contrasena_hash="placeholder_hash",
        activo=True,
        rol_id=1,
        sector_id=1,
    ))

    usuario2 = crear_usuario(Usuarios(
        email="user2@example.com",
        nombre="Roxana",
        apellido="García",
        dni="87654321",
        contrasena_hash="placeholder_hash",
        activo=True,
        rol_id=1,
        sector_id=1,
    ))

    usuario3 = crear_usuario(Usuarios(
        email="user3@example.com",
        nombre="Sergio",
        apellido="López",
        dni="11223344",
        contrasena_hash="placeholder_hash",
        activo=True,
        rol_id=1,
        sector_id=1,
    ))

    # Jefe de Servicio (rol_id=2) - con sector asignado
    jefe_servicio = crear_usuario(Usuarios(
        email="jefe@example.com",
        nombre="Juan",
        apellido="Pérez",
        dni="22334455",
        contrasena_hash="placeholder_hash",
        activo=True,
        rol_id=2,
        sector_id=1,
    ))

    # Servicio de Alimentación (rol_id=3) - sin sector (gestiona todos)
    servicio_alim = crear_usuario(Usuarios(
        email="servicio@example.com",
        nombre="María",
        apellido="González",
        dni="33445566",
        contrasena_hash="placeholder_hash",
        activo=True,
        rol_id=3,
        sector_id=None,
    ))

    # Sector Comedor (rol_id=4) - sin sector (solo lectura global)
    sector_comedor = crear_usuario(Usuarios(
        email="comedor@example.com",
        nombre="Carlos",
        apellido="Rodríguez",
        dni="44556677",
        contrasena_hash="placeholder_hash",
        activo=True,
        rol_id=4,
        sector_id=None,
    ))

    print(f"Created usuarios:\n {usuario1}\n {usuario2}\n {usuario3}\n {jefe_servicio}\n {servicio_alim}\n {sector_comedor}")
    
    
    
    