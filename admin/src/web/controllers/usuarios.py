import logging
from flask import Blueprint, render_template, redirect, url_for, request, flash, abort, session
from src.core.services.session_service import login_required
from src.core.services.permisos_service import admin_permission_required
from src.core.Repository.usuarios_repository import listar_usuarios_busqueda, obtener_usuario_por_id
from src.core.Repository.roles_repository import listar_roles
from src.core.Repository.sectores_repository import listar_sectores
from src.core.services.ajuste_service import obtener_items_por_pagina
from src.core.services.validaciones import calcular_total_paginas, leer_pagina
from src.core.services.usuario_service import (
    crear_usuario as service_crear_usuario,
    editar_usuario as service_editar_usuario,
    cambiar_estado as service_cambiar_estado,
    eliminar_usuario as service_eliminar_usuario,
)

usuarios_bp = Blueprint('usuarios_admin', __name__, url_prefix='/admin/usuarios')

@usuarios_bp.route('/')
@login_required
@admin_permission_required('usuarios','ver') 
def lista_usuarios():
    """Muestra la lista de usuarios con paginación y filtros."""
    # Capturamos todos los argumentos opcionales que viajen en la URL (?email=...&sort=...)
    filtros = request.args.to_dict()
    
    pagina = leer_pagina(request.args.get('page', 1))
    POR_PAGINA = obtener_items_por_pagina()
    
    # 2. Llamamos al repositorio que ahora devuelve dos valores
    lista_usuarios, total_usuarios = listar_usuarios_busqueda(filtros, pagina_actual=pagina, por_pagina=POR_PAGINA)
    
    # 3. Calculamos matemáticamente el total de páginas necesarias
    total_paginas = calcular_total_paginas(total_usuarios, POR_PAGINA)
    
    roles = listar_roles()
    sectores = listar_sectores()
    
    return render_template(
        'admin/usuarios.html', 
        usuarios=lista_usuarios, 
        roles=roles, 
        sectores=sectores,
        filtros_activos=filtros,
        pagina_actual=pagina,     # <-- Mandamos al HTML la página donde está parado
        total_paginas=total_paginas # <-- Mandamos al HTML el límite de páginas
    )

@usuarios_bp.route('/crear', methods=['GET'])
@login_required
@admin_permission_required('usuarios', 'crear')
def admin_crear_usuario_form():
    """Muestra el formulario para crear un nuevo usuario."""
    roles = listar_roles()
    sectores = listar_sectores()
    return render_template('admin/form_usuario.html', usuario=None, roles=roles, sectores=sectores)

@usuarios_bp.route('/crear', methods=['POST'])
@login_required
@admin_permission_required('usuarios', 'crear')
def admin_guardar_nuevo_usuario():
    """Procesa el formulario de creación de un nuevo usuario."""
    logger = logging.getLogger(__name__)
    actor_id = session.get('user_id')
    actor_email = session.get('email', 'desconocido')

    nuevo_usuario, errores = service_crear_usuario(request.form.to_dict())
    if errores:
        return render_template(
            'admin/form_usuario.html', usuario=None, roles=listar_roles(),
            sectores=listar_sectores(), errores=errores
        ), 400

    logger.info(
        "Crear usuario actor_id=%s actor_email=%s nuevo_user_id=%d email=%s rol_id=%d sector_id=%s",
        actor_id, actor_email, nuevo_usuario.id, nuevo_usuario.email,
        nuevo_usuario.rol_id, nuevo_usuario.sector_id
    )
    flash('Usuario registrado exitosamente.', 'success')
    return redirect(url_for('usuarios_admin.lista_usuarios'))

@usuarios_bp.route('/toggle/<int:user_id>', methods=['POST'])
@login_required
@admin_permission_required('usuarios', 'editar')
def toggle_usuario(user_id):
    """Activa o desactiva un usuario según su estado actual."""
    logger = logging.getLogger(__name__)
    actor_id = session.get('user_id')
    actor_email = session.get('email', 'desconocido')

    usuario, error = service_cambiar_estado(user_id)
    if error:
        flash(error, 'error')
    else:
        estado = "desbloqueado" if usuario.activo else "bloqueado"
        flash(f'Usuario {usuario.nombre} {estado} correctamente.', 'success')
        logger.info(
            "Toggle usuario actor_id=%s actor_email=%s target_user_id=%d nuevo_estado=%s",
            actor_id, actor_email, user_id, estado
        )
    return redirect(url_for('usuarios_admin.lista_usuarios'))

@usuarios_bp.route('/editar/<int:user_id>', methods=['GET'])
@login_required
@admin_permission_required('usuarios', 'editar')
def admin_editar_usuario(user_id):
    """Muestra el formulario de edición para un usuario específico."""
    usuario = obtener_usuario_por_id(user_id)
    if usuario is None:
        abort(404)
    roles = listar_roles()
    sectores = listar_sectores()
    return render_template('admin/form_usuario.html', usuario=usuario, roles=roles, sectores=sectores)


@usuarios_bp.route('/editar/<int:user_id>', methods=['POST'])
@login_required
@admin_permission_required('usuarios', 'editar')
def admin_actualizar_usuario(user_id):
    """Procesa el formulario de edición de un usuario específico."""
    logger = logging.getLogger(__name__)
    actor_id = session.get('user_id')
    actor_email = session.get('email', 'desconocido')

    usuario = obtener_usuario_por_id(user_id)
    if usuario is None:
        abort(404)

    datos = request.form.to_dict()
    roles = listar_roles()
    sectores = listar_sectores()
    contrasena = datos.get('contrasena', '')

    # Determinar campos que realmente cambiaron (comparando valor anterior vs nuevo)
    campos_cambiados = []
    contrasena_cambiada = False

    # Mapeo de campos del formulario a atributos del modelo
    campos_comparar = {
        'nombre': ('nombre', str),
        'apellido': ('apellido', str),
        'email': ('email', str),
        'dni': ('dni', str),
        'rol_id': ('rol_id', int),
        'sector_id': ('sector_id', int),
    }

    for campo_form, (attr, caster) in campos_comparar.items():
        if campo_form in datos:
            valor_nuevo = caster(datos[campo_form]) if datos[campo_form] else None
            valor_actual = getattr(usuario, attr, None)
            if valor_nuevo != valor_actual:
                campos_cambiados.append(campo_form)

    # Contraseña: no se loguea el valor, solo si cambió
    if contrasena:
        contrasena_cambiada = True
        campos_cambiados.append('contrasena_cambiada')

    usuario_actualizado, msg_errores = service_editar_usuario(user_id, datos)

    if msg_errores:
        return render_template('admin/form_usuario.html', usuario=usuario, roles=roles, sectores=sectores, errores=msg_errores), 400

    logger.info(
        "Editar usuario actor_id=%s actor_email=%s target_user_id=%d campos_cambiados=%s",
        actor_id, actor_email, user_id, campos_cambiados
    )

    flash('Usuario actualizado correctamente.', 'success')
    return redirect(url_for('usuarios_admin.lista_usuarios'))

@usuarios_bp.route('/eliminar/<int:user_id>', methods=['POST'])
@login_required
@admin_permission_required('usuarios', 'eliminar')
def eliminar_usuario(user_id):
    """Elimina un usuario específico del sistema."""
    logger = logging.getLogger(__name__)
    actor_id = session.get('user_id')
    actor_email = session.get('email', 'desconocido')

    error = service_eliminar_usuario(user_id)
    if error:
        flash(error, 'error')
    else:
        flash('Usuario eliminado definitivamente.', 'success')
        logger.info(
            "Eliminar usuario actor_id=%s actor_email=%s target_user_id=%d",
            actor_id, actor_email, user_id
        )
    return redirect(url_for('usuarios_admin.lista_usuarios'))
