"""Endpoints generales públicos y semi-públicos de la API.

Ofrece tipos de menú, tipos de personal y configuración del sistema.
"""

from flask import Blueprint, jsonify, request, current_app
from .autenticacion_api import token_requerido
from src.core.Repository.menu_repository import listar_tipos_menu
from src.core.Repository.tipos_personal_repository import listar_tipos_personal
from src.core.Repository.ajuste_repository import obtener_ajustes

general_api_bp = Blueprint('general_api', __name__, url_prefix='/api/v1')

@general_api_bp.route('/menu-types', methods=['GET'])
@token_requerido
def listar_tipos_menu_api():
    """ Lista todos los tipos de menú """

    tipos_menu = listar_tipos_menu()

    resultado = [
        {
            "id": tm.id,
            "nombre": tm.nombre
        }
        for tm in tipos_menu
    ]

    return jsonify(resultado), 200


@general_api_bp.route('/personal-types', methods=['GET'])
@general_api_bp.route('/personnel-types', methods=['GET'])
@token_requerido
def listar_tipos_personal_api():
    """ Lista todos los tipos de personal """

    tipos = listar_tipos_personal()

    resultado = [
        {
            "id": tp.id,
            "nombre": tp.nombre
        }
        for tp in tipos
    ]

    return jsonify(resultado), 200

@general_api_bp.route('/configuration', methods=['GET'])
def get_configuration():
    """Devuelve los parámetros generales del sistema."""
    ajustes = obtener_ajustes()
    def fmt(t):
        return t.strftime("%H:%M") if t else "00:00"
    if ajustes is None:
        return jsonify({
            "items_por_pagina": 25,
            "sitio_deshabilitado": False,
            "mensaje_mantenimiento": "El sitio se encuentra en mantenimiento. Por favor, vuelva más tarde.",
            "horarios_comidas": {
                "desayuno": {"inicio": "07:00", "fin": "09:00"},
                "almuerzo": {"inicio": "12:00", "fin": "14:00"},
                "merienda": {"inicio": "16:00", "fin": "17:30"},
                "cena": {"inicio": "20:00", "fin": "21:30"}
            },
            "horario_corte": "18:00"
        }), 200

    return jsonify({
        "items_por_pagina": ajustes.items_por_pagina,
        "sitio_deshabilitado": ajustes.sitio_deshabilitado,
        "mensaje_mantenimiento": ajustes.mensaje_mantenimiento,
        "horarios_comidas": {
            "desayuno": {"inicio": fmt(ajustes.desayuno_inicio), "fin": fmt(ajustes.desayuno_fin)},
            "almuerzo": {"inicio": fmt(ajustes.almuerzo_inicio), "fin": fmt(ajustes.almuerzo_fin)},
            "merienda": {"inicio": fmt(ajustes.merienda_inicio), "fin": fmt(ajustes.merienda_fin)},
            "cena": {"inicio": fmt(ajustes.cena_inicio), "fin": fmt(ajustes.cena_fin)}
        },
        "horario_corte": fmt(ajustes.horario_corte)
    }), 200