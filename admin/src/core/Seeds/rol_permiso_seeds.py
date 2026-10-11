from src.core.Repository.roles_repository import listar_roles
from src.core.Repository.permisos_repository import listar_permisos
from src.core.Repository.rol_permiso_repository import asignar_permiso

def run():
    roles = listar_roles()
    permisos = listar_permisos()

    admin = next((r for r in roles if r.nombre == "Administrador"), None)
    if admin is None:
        return

    for permiso in permisos:
        asignar_permiso(admin.id, permiso.id)

    # Jefe de Servicio: solo ver cupos
    jefe = next((r for r in roles if r.nombre == "Jefe de Servicio"), None)
    if jefe:
        for p in permisos:
            if p.modulo == "cupos" and p.accion == "ver":
                asignar_permiso(jefe.id, p.id)
            if p.modulo == "personal" and p.accion in ("ver", "crear", "editar", "eliminar"):
                asignar_permiso(jefe.id, p.id)
            if p.modulo == "sector" and p.accion in ("ver"):
                asignar_permiso(jefe.id, p.id)
    
    # Sector Comedor: solo ver cupos
    comedor = next((r for r in roles if r.nombre == "Sector Comedor"), None)
    if comedor:
        for p in permisos:
            if p.modulo == "cupos" and p.accion == "ver":
                asignar_permiso(comedor.id, p.id)
            if p.modulo == "personal" and p.accion == "ver":
                asignar_permiso(comedor.id, p.id)
            if p.modulo == "comidas-autorizadas" and p.accion == "ver":
                asignar_permiso(comedor.id, p.id)
            if p.modulo == "sector" and p.accion in ("ver"):
                asignar_permiso(comedor.id, p.id)

    # Servicio de Alimentación: ver, crear, editar cupos
    servicio = next((r for r in roles if r.nombre == "Servicio de Alimentación"), None)
    if servicio:
        for p in permisos:
            if p.modulo == "cupos" and p.accion in ("ver", "crear", "editar"):
                asignar_permiso(servicio.id, p.id)
            if p.modulo == "personal" and p.accion in ("ver", "crear", "editar", "eliminar"):
                asignar_permiso(servicio.id, p.id)
            if p.modulo == "comidas-autorizadas" and p.accion == "ver":
                asignar_permiso(servicio.id, p.id)
            if p.modulo == "sector" and p.accion in ("ver"):
                asignar_permiso(servicio.id, p.id)
