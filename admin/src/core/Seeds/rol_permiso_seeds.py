from src.core.repository.roles_repository import listar_roles
from src.core.repository.permisos_repository import listar_permisos
from src.core.repository.rol_permiso_repository import asignar_permiso

def run():
    roles = listar_roles()
    permisos = listar_permisos()

    admin = next((r for r in roles if r.nombre == "Administrador"), None)
    if admin is None:
        return

    for permiso in permisos:
        asignar_permiso(admin.id, permiso.id)