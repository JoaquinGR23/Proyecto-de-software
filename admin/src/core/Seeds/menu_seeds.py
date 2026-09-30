from src.core.models.tipo_menu import TipoMenu
from src.core.repository.menu_repository import crear_tipo_menu, obtener_tipo_menu_por_nombre

def run():
    nombres = ["General", "Vegetariano", "Celíaco"] 
    
    for nombre in nombres:
        if not obtener_tipo_menu_por_nombre(nombre):
            crear_tipo_menu(TipoMenu(nombre=nombre))