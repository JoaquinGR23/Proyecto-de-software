from src.core.database import db
from src.core.models.pedido import Pedido
from src.core.models.detalle_pedido import DetallePedido
from src.core.models.personal import Personal
from src.core.models.sectores import Sectores
from src.core.models.tipo_menu import TipoMenu

def crear_pedido(pedido: Pedido) -> Pedido:
    db.session.add(pedido)
    db.session.commit()
    return pedido

def listar_pedidos():
    return db.session.query(Pedido).all()

def obtener_pedido(sector_id: int, fecha) -> Pedido | None:
    return db.session.query(Pedido).filter_by(sector_id=sector_id, fecha=fecha).first()

def actualizar_pedido(id: int, **campos) -> Pedido | None:
    pedido = db.session.query(Pedido).get(id)
    if pedido is None:
        return None
    for campo, valor in campos.items():
        setattr(pedido, campo, valor)
    db.session.commit()
    return pedido

def obtener_comidas_autorizadas(fecha=None, dni=None, nombre=None, sector_id=None, tipo_comida=None, person_id=None):
    # Si viene person_id, no exigimos otros filtros de búsqueda
    if not any([fecha, dni, nombre, sector_id, tipo_comida, person_id]):
        return False, "Debe especificar al menos un filtro de búsqueda.", []

    query = db.session.query(DetallePedido, Pedido, Personal, Sectores, TipoMenu)\
        .join(Pedido, DetallePedido.pedido_id == Pedido.id)\
        .join(Personal, DetallePedido.persona_id == Personal.id)\
        .outerjoin(Sectores, Personal.sector_id == Sectores.id)\
        .join(TipoMenu, DetallePedido.tipo_menu_id == TipoMenu.id)\
        .filter(DetallePedido.autorizado == True)\
        .filter(func.lower(Pedido.estado).in_(['autorizado', 'confirmado', 'aprobado']))

    # Filtro directo por persona_id si viene especificado
    if person_id:
        query = query.filter(Personal.id == person_id)

    if fecha:
        query = query.filter(Pedido.fecha == fecha)
        
    if dni:
        dni_clean = str(dni).strip()
        query = query.filter(Personal.dni == dni_clean)
        
    if nombre:
        filtro_nombre = f"%{nombre}%"
        query = query.filter(
            (Personal.nombre.ilike(filtro_nombre)) | (Personal.apellido.ilike(filtro_nombre))
        )
        
    if sector_id:
        query = query.filter(Pedido.sector_id == sector_id)
        
    if tipo_comida:
        query = query.filter(DetallePedido.tipo_comida.ilike(f"%{tipo_comida.strip()}%"))

    resultados = query.all()
    return True, None, resultados