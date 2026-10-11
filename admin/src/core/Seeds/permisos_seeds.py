from src.core.models.permiso import Permiso
from src.core.Repository.permisos_repository import crear_permiso, obtener_permiso_especifico

def run():
    modulos = {
        "usuarios": ["ver", "crear", "editar", "eliminar"],
        "sectores": ["ver", "crear", "editar", "eliminar"],
        "personal": ["ver", "crear", "editar", "eliminar"],
        "pedidos": ["ver", "crear", "editar", "eliminar", "autorizar"],
        "cupos": ["ver", "crear", "editar", "eliminar"],
        "entregas": ["ver", "crear"],
        "ajustes": ["ver", "editar"],
        "comidas-autorizadas": ["ver"]
    }

    for modulo, acciones in modulos.items():
        for accion in acciones:
            if not obtener_permiso_especifico(modulo, accion):
                crear_permiso(Permiso(modulo=modulo, accion=accion))
