from src.core.models.permiso import Permiso
from src.core.Repository.permisos_repository import crear_permiso, obtener_permiso_especifico

def run():
    """Crea permisos iniciales para los módulos y acciones especificadas si no existen en la base de datos."""
    modulos = {
        "usuarios": ["ver", "crear", "editar", "eliminar","editarRol"],
        "sectores": ["ver", "crear", "editar", "eliminar"],
        "tipos_menu": ["ver", "crear", "editar", "eliminar"],
        "comidas-autorizadas": ["ver"],
        "personal": ["ver", "crear", "editar", "eliminar"],
        "pedidos": ["ver", "crear", "editar", "eliminar", "autorizar"],
        "cupos": ["ver", "crear", "editar", "eliminar"],
        "entregas": ["ver", "crear", "detalle", "resumen"],
        "ajustes": ["ver", "editar"]
    }

    for modulo, acciones in modulos.items():
        for accion in acciones:
            if not obtener_permiso_especifico(modulo, accion):
                crear_permiso(Permiso(modulo=modulo, accion=accion))
