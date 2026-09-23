from src.core.models.tipo_personal import TipoPersonal
from src.core.Repository.tipos_personal_repository import crear_tipo_personal, obtener_tipo_personal_por_nombre

def run():
    nombres = ["Residente", "Personal Fijo"] 
    
    for nombre in nombres:
        if not obtener_tipo_personal_por_nombre(nombre):
            crear_tipo_personal(TipoPersonal(nombre=nombre))