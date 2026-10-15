from src.core.models.tipo_menu import TipoMenu
from src.core.Repository.menu_repository import crear_tipo_menu, obtener_tipo_menu_por_nombre

def run():
    """Crea tipos de menú iniciales si no existen en la base de datos."""
    nombres = ["General", "Vegetariano", "Celíaco"] 
    
    for nombre in nombres:
        if not obtener_tipo_menu_por_nombre(nombre):
            crear_tipo_menu(TipoMenu(nombre=nombre))