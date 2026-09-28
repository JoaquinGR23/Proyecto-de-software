from flask import Blueprint, render_template, request, url_for
import requests
from src.core.Repository.sectores_repository import listar_sectores
from src.core.Repository.tipos_personal_repository import listar_tipos_personal
from src.core.Repository.menu_repository import listar_tipos_menu

bp = Blueprint('personal', __name__, url_prefix='/personnel')

@bp.get('/')
def index():
    respuesta = requests.get(url_for('personal_api.api_listar_personal', _external=True), params=request.args)
    
    personas = []
    if respuesta.status_code == 200:
        personas = respuesta.json()

    sectores = listar_sectores()
    tipos_personal = listar_tipos_personal()
    tipos_menu = listar_tipos_menu()

    return render_template('personal/index.html', personas=personas, sectores=sectores,
        tipos_personal=tipos_personal,
        tipos_menu=tipos_menu)