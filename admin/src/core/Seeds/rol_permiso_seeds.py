from src.core.Repository.roles_repository import listar_roles
from src.core.Repository.permisos_repository import listar_permisos
from src.core.Repository.rol_permiso_repository import asignar_permiso

# Permisos por rol según el enunciado: {rol: {modulo: [acciones]}}
PERMISOS_POR_ROL = {
    # Acceso a todo
    "Administrador": {
        "usuarios": ["ver", "crear", "editar", "eliminar"],
        "sectores": ["ver", "crear", "editar", "eliminar"],
        "personal": ["ver", "crear", "editar", "eliminar"],
        "pedidos": ["ver", "crear", "editar", "eliminar", "autorizar"],
        "cupos": ["ver", "crear", "editar", "eliminar"],
        "entregas": ["ver", "crear"],
        "ajustes": ["ver", "editar"],
    },
    # Registra y gestiona los pedidos de su sector, gestiona personal y consulta su cupo.
    "Jefe de Servicio": {
        "pedidos": ["ver", "crear", "editar", "eliminar"],
        "personal": ["ver", "crear", "editar", "eliminar"],
        "cupos": ["ver"],
    },
    # Revisa y autoriza/rechaza pedidos de todos los sectores, administra cupos,
    # gestiona personal y consulta sectores y entregas.
    "Servicio de Alimentación": {
        "pedidos": ["ver", "autorizar"],
        "cupos": ["ver", "crear", "editar"],
        "personal": ["ver", "crear", "editar", "eliminar"],
        "entregas": ["ver"],
    },
    # Consulta autorizaciones y registra entregas.
    "Sector Comedor": {
        "personal": ["ver"],
        "cupos": ["ver"],
        "entregas": ["ver", "crear"],
    },
}


def run():
    roles = {r.nombre: r for r in listar_roles()}
    permisos = {(p.modulo, p.accion): p for p in listar_permisos()}

    for nombre_rol, modulos in PERMISOS_POR_ROL.items():
        rol = roles.get(nombre_rol)
        if rol is None:
            continue
        for modulo, acciones in modulos.items():
            for accion in acciones:
                permiso = permisos.get((modulo, accion))
                if permiso is not None:
                    asignar_permiso(rol.id, permiso.id)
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
