from src.core.models.usuarios import Usuarios
from src.core.models.rol import Roles
from src.core.models.sectores import Sectores
from src.core.Repository.usuarios_repository import crear_usuario, listar_usuarios, actualizar_usuario

def run():
    usuario1 = crear_usuario(Usuarios(
        email="user@example.com",
        nombre="Primer",
        apellido="Usuario",
        contrasena_hash="placeholder_hash",
        activo=True,
        rol_id=1,
        sector_id=1,
    ))

    usuario2 = crear_usuario(Usuarios(
        email="user2@example.com",
        nombre="Segundo",
        apellido="Usuario",
        contrasena_hash="placeholder_hash",
        activo=True,
        rol_id=1,
        sector_id=1,
    ))

    usuario3 = crear_usuario(Usuarios(
        email="user3@example.com",
        nombre="Tercer",
        apellido="Usuario",
        contrasena_hash="placeholder_hash",
        activo=True,
        rol_id=1,
        sector_id=1,
    ))

    print(f"✅Created usuarios:\n {usuario1}\n {usuario2}\n {usuario3}")