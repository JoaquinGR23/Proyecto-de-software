from flask import Blueprint, render_template, request
from datetime import date
from src.core.Repository.personal.personal_repository import listar_personal, obtener_personal_por_id
from src.core.Repository.sectores_repository import listar_sectores
from src.core.Repository.tipos_personal_repository import listar_tipos_personal
from src.core.Repository.menu_repository import listar_tipos_menu


bp = Blueprint('personal', __name__, url_prefix='/personnel')

@bp.get('/')
def index():
    # 1. Extraer filtros de los query params (request.args)
    filtros = {
        'dni': request.args.get('dni', type=str),
        'nombre': request.args.get('nombre', type=str),
        'sector': request.args.get('sector', type=int),
        'tipo_personal': request.args.get('tipo_personal', type=int),
        'tipo_menu': request.args.get('tipo_menu', type=int),
        'estado': request.args.get('estado', type=str)
    }
    
    # 2. Descartar valores nulos o vacíos
    filtros_activos = {k: v for k, v in filtros.items() if v is not None and v != ''}

    # 3. Consultar directamente al repository
    lista = listar_personal(filtros_activos)

    # 4. Formatear la lista de objetos persona para el template
    personas = [
        {
            "id": p.id, 
            "dni": p.dni, 
            "nombre": p.nombre, 
            "apellido": p.apellido,
            "tipo_personal": p.tipo_personal.nombre if p.tipo_personal else None,
            "sector": p.sector.nombre if p.sector else "Sin sector (Residente)",
            "tipo_menu": p.tipo_menu.nombre if p.tipo_menu else None,
            "activo": p.activo
        }
        for p in lista
    ]

    # 5. Cargar datos auxiliares para los select/filtros
    sectores = listar_sectores()
    tipos_personal = listar_tipos_personal()
    tipos_menu = listar_tipos_menu()

    return render_template(
        'personal/index.html', 
        personas=personas, 
        sectores=sectores,
        tipos_personal=tipos_personal,
        tipos_menu=tipos_menu
    )


@bp.get('/<int:person_id>')
def detalle(person_id):
    persona = obtener_personal_por_id(person_id)
    if not persona:
        return render_template('404.html'), 404


    persona_dto = {
        "id": persona.id,
        "dni": persona.dni,
        "nombre": persona.nombre,
        "apellido": persona.apellido,
        "tipo_personal": persona.tipo_personal.nombre if persona.tipo_personal else None,
        "sector": persona.sector.nombre if persona.sector else "Sin sector (Residente)",
        "tipo_menu": persona.tipo_menu.nombre if persona.tipo_menu else None,
        "activo": persona.activo,
    }

    return render_template('personal/detalle.html', persona=persona_dto)

@bp.get('/<int:sector_id>/personnel')
def listar_personal_sector(sector_id):

    fecha = request.args.get('fecha')
    fecha_seleccionada = fecha if fecha else date.today().isoformat()

    filtros = {
        'sector': sector_id,
        'estado': 'activo'
    }

    personal = listar_personal(filtros)

    return render_template(
        'personal/index.html',
        personas=personal,
        sector_filtro=sector_id,  # Pasás el objeto sector si filtraste por uno
        fecha=fecha_seleccionada
    )