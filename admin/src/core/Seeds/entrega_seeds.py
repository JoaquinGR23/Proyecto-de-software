from src.core.models.entrega import Entrega
from src.core.Repository.entrega_repository import crear_entrega, listar_entregas
from src.core.Repository.personal_repository import obtener_personal_por_dni

def run():
    if listar_entregas():
        return  # ya hay al menos una entrega cargada

    ana = obtener_personal_por_dni("30111222")
    
    if ana is not None:
        crear_entrega(Entrega(
            entregado_por=1,  # usuario id 1
            retirado_por_persona_id=ana.id,
        ))