import logging
from flask import Blueprint, render_template, redirect, url_for, request, flash, abort, session
from src.core.services.session_service import login_required
from src.core.services.permisos_service import admin_permission_required
from src.core.Repository.sectores_repository import listar_sectores
from src.core.services.cupo_service import (
    crear_cupo as service_crear_cupo,
    editar_cupo as service_editar_cupo,
    listar_cupos as service_listar_cupos,
    eliminar_cupo as service_eliminar_cupo,
)

cupos_bp = Blueprint('cupos_admin', __name__, url_prefix='/admin/cupos')

@cupos_bp.route('/')
@login_required
@admin_permission_required('cupos', 'ver')
def lista_cupos():
    """Muestra la lista de cupos con paginación y filtros."""
    filtros = request.args.to_dict()
    
    cupos, total ,pagina_actual, total_paginas = service_listar_cupos(filtros, request.args.get('page'))
    
    sectores = listar_sectores()
    
    return render_template(
        'admin/cupos.html',
        cupos=cupos,
        sectores=sectores,
        filtros_activos=filtros,
        pagina_actual=pagina_actual,
        total_paginas=total_paginas,
    )

@cupos_bp.route('/crear', methods=['GET'])
@login_required
@admin_permission_required('cupos', 'crear')
def admin_crear_cupo_form():
    """Muestra el formulario para crear un nuevo cupo."""
    sectores_activos = [s for s in listar_sectores() if s.activo]
    return render_template('admin/form_cupo.html', cupo=None, sectores=sectores_activos, errores={})


@cupos_bp.route('/crear', methods=['POST'])
@login_required
@admin_permission_required('cupos', 'crear')
def admin_guardar_nuevo_cupo():
    """Procesa el formulario de creación de un nuevo cupo."""
    logger = logging.getLogger(__name__)
    actor_id = session.get('user_id')
    actor_email = session.get('email', 'desconocido')

    datos = request.form.to_dict()
    sectores_activos = [s for s in listar_sectores() if s.activo]

    cupo_creado, errores = service_crear_cupo(datos)

    if errores:
        for mensaje in errores.values():
            flash(mensaje, 'error')
        return render_template('admin/form_cupo.html', cupo=None, sectores=sectores_activos, errores={}), 400

    logger.info(
        "Crear cupo actor_id=%s actor_email=%s cupo_id=%d sector_id=%s tipo_comida=%s cantidad=%s",
        actor_id, actor_email, cupo_creado.id,
        datos.get('sector_id'), datos.get('tipo_comida'), datos.get('cantidad')
    )

    flash('Cupo creado exitosamente.', 'success')
    return redirect(url_for('cupos_admin.lista_cupos'))

@cupos_bp.route('/editar/<int:cupo_id>', methods=['GET'])
@login_required
@admin_permission_required('cupos', 'editar')
def admin_editar_cupo(cupo_id):
    """Muestra el formulario de edición para un cupo específico."""
    from src.core.Repository.cupo_repository import obtener_cupo_por_id
    cupo = obtener_cupo_por_id(cupo_id)
    if cupo is None:
        abort(404)
    sectores = listar_sectores()
    return render_template('admin/form_cupo.html', cupo=cupo, sectores=sectores, errores={})

@cupos_bp.route('/editar/<int:cupo_id>', methods=['POST'])
@login_required
@admin_permission_required('cupos', 'editar')
def admin_actualizar_cupo(cupo_id):
    """Procesa el formulario de edición de un cupo específico."""
    logger = logging.getLogger(__name__)
    actor_id = session.get('user_id')
    actor_email = session.get('email', 'desconocido')

    from src.core.Repository.cupo_repository import obtener_cupo_por_id
    cupo = obtener_cupo_por_id(cupo_id)
    if cupo is None:
        abort(404)

    datos = request.form.to_dict()
    sectores = listar_sectores()

    # Determinar campos que realmente cambiaron (comparando valor anterior vs nuevo)
    campos_cambiados = []

    campos_comparar = {
        'sector_id': ('sector_id', int),
        'tipo_comida': ('tipo_comida', str),
        'cantidad': ('cantidad', int),
    }

    for campo_form, (attr, caster) in campos_comparar.items():
        if campo_form in datos:
            valor_nuevo = caster(datos[campo_form]) if datos[campo_form] else None
            valor_actual = getattr(cupo, attr, None)
            if valor_nuevo != valor_actual:
                campos_cambiados.append(campo_form)

    cupo_actualizado, errores = service_editar_cupo(cupo_id, datos)

    if errores:
        for mensaje in errores.values():
            flash(mensaje, 'error')
        return render_template('admin/form_cupo.html', cupo=cupo, sectores=sectores, errores={}), 400

    logger.info(
        "Editar cupo actor_id=%s actor_email=%s cupo_id=%d campos_cambiados=%s",
        actor_id, actor_email, cupo_id, campos_cambiados
    )

    flash('Cupo actualizado correctamente.', 'success')
    return redirect(url_for('cupos_admin.lista_cupos'))

@cupos_bp.route('/eliminar/<int:cupo_id>', methods=['POST'])
@login_required
@admin_permission_required('cupos', 'eliminar')
def admin_eliminar_cupo(cupo_id):
    """Elimina un cupo específico del sistema."""
    logger = logging.getLogger(__name__)
    actor_id = session.get('user_id')
    actor_email = session.get('email', 'desconocido')

    ok, errores = service_eliminar_cupo(cupo_id)

    if not ok:
        for mensaje in errores.values():
            flash(mensaje, 'error')
    else:
        flash('Cupo eliminado correctamente.', 'success')
        logger.info(
            "Eliminar cupo actor_id=%s actor_email=%s cupo_id=%d",
            actor_id, actor_email, cupo_id
        )

    return redirect(url_for('cupos_admin.lista_cupos'))