"""Controlador administrativo para ajustes del sistema.

Gestión de configuración como mantenimiento, horarios e items por página.
"""

import logging
from flask import Blueprint, render_template, redirect, url_for, request, flash, session
from src.core.services.session_service import login_required
from src.core.services.permisos_service import admin_permission_required
from src.core.Repository.ajuste_repository import obtener_ajustes
from src.core.services.ajuste_service import editar_ajustes, AjusteValidationError

ajustes_bp = Blueprint('ajustes_admin', __name__, url_prefix='/admin/ajustes')

@ajustes_bp.route('/', methods=['GET'])
@login_required
@admin_permission_required('ajustes', 'ver')
def ajustes_form():
    """Muestra el formulario de ajustes del sistema."""
    ajustes = obtener_ajustes()
    return render_template('admin/ajustes.html', ajustes=ajustes, errors={}, form_data={})

@ajustes_bp.route('/', methods=['POST'])
@login_required
@admin_permission_required('ajustes', 'editar')
def ajustes_guardar():
    """Procesa el formulario de ajustes del sistema."""
    logger = logging.getLogger(__name__)
    actor_id = session.get('user_id')
    actor_email = session.get('email', 'desconocido')

    datos = request.form.to_dict()

    # Capturar valores anteriores para el log
    ajustes_antes = obtener_ajustes()
    sitio_deshabilitado_antes = ajustes_antes.sitio_deshabilitado if ajustes_antes else False
    items_por_pagina_antes = ajustes_antes.items_por_pagina if ajustes_antes else 25

    datos["sitio_deshabilitado"] = "sitio_deshabilitado" in request.form

    try:
        editar_ajustes(datos)

        # Obtener valores después
        ajustes_despues = obtener_ajustes()
        sitio_deshabilitado_despues = ajustes_despues.sitio_deshabilitado if ajustes_despues else False
        items_por_pagina_despues = ajustes_despues.items_por_pagina if ajustes_despues else 25
        mensaje_cambiado = (
            ajustes_antes.mensaje_mantenimiento != ajustes_despues.mensaje_mantenimiento
            if ajustes_antes and ajustes_despues else False
        )

        logger.info(
            "Guardar ajustes actor_id=%s actor_email=%s "
            "sitio_deshabilitado_antes=%s sitio_deshabilitado_despues=%s "
            "items_por_pagina_antes=%d items_por_pagina_despues=%d mensaje_mantenimiento_cambiado=%s",
            actor_id, actor_email,
            sitio_deshabilitado_antes, sitio_deshabilitado_despues,
            items_por_pagina_antes, items_por_pagina_despues, mensaje_cambiado
        )

        flash('Ajustes guardados correctamente.', 'success')
    except AjusteValidationError as e:
        flash('Hay campos con errores. Revisalos.', 'error')
        ajustes = obtener_ajustes()
        return render_template('admin/ajustes.html', ajustes=ajustes, errors=e.errors, form_data=request.form), 400
    except ValueError as e:
        flash(str(e), 'error')
        ajustes = obtener_ajustes()
        return render_template('admin/ajustes.html', ajustes=ajustes, errors={}, form_data=request.form), 400
    except Exception:
        flash('Error interno al guardar los ajustes.', 'error')
        return redirect(url_for('ajustes_admin.ajustes_form'))

    return redirect(url_for('ajustes_admin.ajustes_form'))

