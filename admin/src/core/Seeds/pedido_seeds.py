from datetime import date, datetime, timedelta, timezone
from src.core.models.enums import EstadoPedido
from src.core.models.pedido import Pedido
from src.core.models.sectores import Sectores
from src.core.models.usuarios import Usuarios
from src.core.Repository.pedido_repository import crear_pedido, obtener_pedido
from src.core.Repository.sectores_repository import crear_sector, obtener_sector_por_id
from src.core.Repository.usuarios_repository import crear_usuario, existe_usuario

# Pedidos de prueba para la API: (sector_id, días respecto de hoy, estado)
# Los detalles de cada uno se cargan en detalle_pedido_seeds.py
PEDIDOS_PRUEBA = [
    (1, -3, EstadoPedido.autorizado),
    (1, -2, EstadoPedido.rechazado),
    (1, -1, EstadoPedido.autorizado),
    (1, 1, EstadoPedido.confirmado),
    (1, 2, EstadoPedido.confirmado),
    (2, 1, EstadoPedido.confirmado),  # de otro sector: para probar el 403
]


def run():
    """Crea pedidos de prueba para el sector 1 y un pedido para el sector 2 si no existen ya."""
    if not obtener_pedido(sector_id=1, fecha=date.today()):
        crear_pedido(Pedido(
            sector_id=1,
            fecha=date.today(),
            estado=EstadoPedido.autorizado.value,
            creado_por=1,  # usuario id 1, seed de usuarios_seeds
            revisado_por=1,  # usuario id 1, seed de usuarios_seeds
            revisado_en=datetime.now(timezone.utc)
        ))

    _cargar_pedidos_prueba()


def _cargar_pedidos_prueba():
    # Sector 2 y su Jefe de Servicio (contraseña: placeholder_hash)
    if obtener_sector_por_id(2) is None:
        crear_sector(Sectores(id=2, nombre="Sector 2", descripcion="Segundo sector de prueba", activo=True))
    if not existe_usuario("jefe2@example.com"):
        crear_usuario(Usuarios(
            email="jefe2@example.com", nombre="Laura", apellido="Fernández", dni="55667788",
            contrasena_hash="placeholder_hash", activo=True, rol_id=2, sector_id=2))

    jefes = {1: existe_usuario("jefe@example.com"), 2: existe_usuario("jefe2@example.com")}
    servicio = existe_usuario("servicio@example.com")

    for sector_id, dias, estado in PEDIDOS_PRUEBA:
        fecha = date.today() + timedelta(days=dias)
        if obtener_pedido(sector_id=sector_id, fecha=fecha):
            continue
        pedido = Pedido(sector_id=sector_id, fecha=fecha, estado=estado.value, creado_por=jefes[sector_id].id)
        if estado != EstadoPedido.confirmado:
            pedido.revisado_por = servicio.id
            pedido.revisado_en = datetime.now(timezone.utc)
        if estado == EstadoPedido.rechazado:
            pedido.motivo_rechazo = "Pedido de prueba rechazado"
        crear_pedido(pedido)
