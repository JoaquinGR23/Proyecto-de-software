from src.core.Repository.roles_repository import listar_roles
from src.core.Repository.permisos_repository import listar_permisos
from src.core.Repository.rol_permiso_repository import asignar_permiso

# Permisos por rol según el enunciado: {rol: {modulo: [acciones]}}
PERMISOS_POR_ROL = {
    # Acceso a todo
    "Administrador": {
        "usuarios": ["ver", "crear", "editar", "eliminar", "editarRol"],
        "sectores": ["ver", "crear", "editar", "eliminar"],
        "personal": ["ver", "crear", "editar", "eliminar"],
        "pedidos": ["ver", "crear", "editar", "eliminar", "autorizar"],
        "cupos": ["ver", "crear", "editar", "eliminar"],
        "entregas": ["ver", "crear", "detalle", "resumen"],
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
        "entregas": ["ver", "detalle", "resumen"],
    },
    # Consulta autorizaciones y registra entregas.
    "Sector Comedor": {
        "personal": ["ver"],
        "cupos": ["ver"],
        "entregas": ["ver", "crear", "detalle", "resumen"],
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
