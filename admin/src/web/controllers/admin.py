import logging

from flask import Blueprint, render_template, redirect, url_for, request, flash, abort, session
from src.core.database import db
from src.core.models.usuarios import Usuarios 
#decoradores
from src.core.services.session_service import login_required
from src.core.services.permisos_service import admin_permission_required
#se importa la función obtener_todos_los_usuarios 
from src.core.Repository.usuarios_repository import (  
    listar_usuarios_busqueda, 
)
from src.core.Repository.usuarios_repository import (   
    listar_usuarios_busqueda,
    cambiar_rol_de_usuario, 
    crear_usuario,
    obtener_usuario_por_id
)
from src.core.Repository.ajuste_repository import obtener_ajustes
from src.core.services.ajuste_service import editar_ajustes, obtener_items_por_pagina
from src.core.Repository.roles_repository import listar_roles
from src.core.Repository.sectores_repository import listar_sectores
from src.core.services.usuario_service import editar_usuario as service_editar_usuario
from src.core.services.cupo_service import (
    crear_cupo as service_crear_cupo,
    editar_cupo as service_editar_cupo,
    listar_cupos as service_listar_cupos,
    eliminar_cupo as service_eliminar_cupo,
)

import re, math

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

@admin_bp.route('/dashboard')
@login_required
def dashboard():
    """Muestra el panel de administración."""
    return render_template('admin/dashboard.html')

@admin_bp.route('/dashboard/usuarios')
@login_required
@admin_permission_required('usuarios','ver') 
def lista_usuarios():
    """Muestra la lista de usuarios con paginación y filtros."""
    # Capturamos todos los argumentos opcionales que viajen en la URL (?email=...&sort=...)
    filtros = request.args.to_dict()
    
    # 1. Capturamos la página actual de la URL (por defecto la 1)
    try:
        pagina = int(request.args.get('page', 1))
        if pagina < 1: pagina = 1
    except ValueError:
        pagina = 1
        
    POR_PAGINA = obtener_items_por_pagina()
    
    # 2. Llamamos al repositorio que ahora devuelve dos valores
    lista_usuarios, total_usuarios = listar_usuarios_busqueda(filtros, pagina_actual=pagina, por_pagina=POR_PAGINA)
    
    # 3. Calculamos matemáticamente el total de páginas necesarias
    total_paginas = math.ceil(total_usuarios / POR_PAGINA) if total_usuarios > 0 else 1
    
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


@admin_bp.route('/perfil')
@login_required
def perfil():
    """Muestra los datos del usuario autenticado (solo lectura)."""
    usuario = obtener_usuario_por_id(session['user_id'])
    if usuario is None:
        abort(404)
    return render_template('admin/perfil.html', usuario=usuario)


@admin_bp.route('/usuarios/crear', methods=['GET'])
@login_required
def admin_crear_usuario_form():
    """Muestra el formulario para crear un nuevo usuario."""
    roles = listar_roles()
    sectores = listar_sectores()
    return render_template('admin/form_usuario.html', usuario=None, roles=roles, sectores=sectores)

@admin_bp.route('/usuarios/crear', methods=['POST'])
@login_required
def admin_guardar_nuevo_usuario():
    """Procesa el formulario de creación de un nuevo usuario."""
    logger = logging.getLogger(__name__)
    actor_id = session.get('user_id')
    actor_email = session.get('email', 'desconocido')

    datos = request.form.to_dict()
    roles = listar_roles()
    sectores = listar_sectores()

    errores = {}

    # Validaciones obligatorias básicas
    if not datos.get('nombre', '').strip():
        errores['nombre'] = "El nombre es obligatorio."
    if not datos.get('apellido', '').strip():
        errores['apellido'] = "El apellido es obligatorio."

    # 1. Validación de Email básico con @
    email = datos.get('email', '').strip()
    if '@' not in email:
        errores['email'] = "El correo electrónico ingresado no es válido (Debe contener @)."

    # 2. Validación de DNI (7 u 8 dígitos numéricos)
    dni = datos.get('dni', '').strip()
    if not re.match(r'^\d{7,8}$', dni):
        errores['dni'] = "El DNI debe contener únicamente entre 7 y 8 caracteres numéricos."

    # 3. Validación de contraseñas idénticas
    contrasena = datos.get('contrasena', '')
    if not contrasena:
        errores['contrasena'] = "La contraseña es obligatoria para nuevos usuarios."
    elif contrasena != datos.get('confirmar_contrasena', ''):
        errores['contrasena'] = "Las contraseñas ingresadas no coinciden."

    # 4. CONDICIONES DE CONTRASEÑA SEGURA (Dejadas comentadas para el futuro)
    # -------------------------------------------------------------------------
    # elif len(contrasena) < 8:
    #     errores['contrasena'] = "La contraseña debe tener al menos 8 caracteres."
    # elif not any(char.isupper() for char in contrasena):
    #     errores['contrasena'] = "La contraseña debe incluir al menos una mayúscula."
    # elif not any(char.isdigit() for char in contrasena):
    #     errores['contrasena'] = "La contraseña debe incluir al menos un número."
    # -------------------------------------------------------------------------

    if not datos.get('rol_id'):
        errores['rol_id'] = "Debe seleccionar un rol para el usuario."

    if errores:
        return render_template('admin/form_usuario.html', usuario=None, roles=roles, sectores=sectores, errores=errores), 400

    # Manejo del sector id para evitar errores Not Null
    id_sector_seleccionado = datos.get('sector_id')

    if not id_sector_seleccionado or id_sector_seleccionado == "":
        id_sector_seleccionado = 1

    nuevo_usuario = Usuarios(
        nombre=datos.get('nombre'),
        apellido=datos.get('apellido'),
        email=email,
        dni=dni,
        rol_id=int(datos.get('rol_id')),
        sector_id=int(id_sector_seleccionado),
        contrasena_hash=contrasena,
        activo=True
    )

    try:
        crear_usuario(nuevo_usuario)
        logger.info(
            "Crear usuario actor_id=%s actor_email=%s nuevo_user_id=%d email=%s rol_id=%d sector_id=%d",
            actor_id, actor_email, nuevo_usuario.id, email, int(datos.get('rol_id')), int(id_sector_seleccionado)
        )
        flash('Usuario registrado exitosamente.', 'success')
    except Exception as e:
        db.session.rollback()

        flash('Ocurrió un error. El Email o DNI ya se encuentran registrados.', 'error')
        return render_template('admin/form_usuario.html', usuario=None, roles=roles, sectores=sectores), 500
        
    return redirect(url_for('admin.lista_usuarios'))


@admin_bp.route('/usuarios/toggle/<int:user_id>', methods=['POST'])
# @login_required
def toggle_usuario(user_id):
    """Activa o desactiva un usuario según su estado actual."""
    logger = logging.getLogger(__name__)
    actor_id = session.get('user_id')
    actor_email = session.get('email', 'desconocido')

    usuario = db.session.query(Usuarios).get(user_id)
    if usuario:
        # REGLA DE NEGOCIO: Si el usuario es Administrador (rol_id == 1), no se puede bloquear
        if usuario.rol_id == 1 and usuario.activo:
            flash('Por cuestiones de seguridad, los usuarios con rol Administrador no pueden ser bloqueados.', 'error')
        else:
            nuevo_estado = not usuario.activo
            usuario.activo = nuevo_estado
            db.session.commit()
            estado = "desbloqueado" if nuevo_estado else "bloqueado"
            flash(f'Usuario {usuario.nombre} {estado} correctamente.', 'success')
            logger.info(
                "Toggle usuario actor_id=%s actor_email=%s target_user_id=%d nuevo_estado=%s",
                actor_id, actor_email, user_id, estado
            )
    else:
        flash('El usuario no existe.', 'error')
    return redirect(url_for('admin.lista_usuarios'))


@admin_bp.route('/usuarios/cambiar-rol/<int:user_id>', methods=['POST'])
#@login_required

def admin_cambiar_rol(user_id):
    """Cambia el rol de un usuario específico."""
    # Por ejemplo, le asignamos el rol_id = 2 de forma directa para probar
    cambiar_rol_de_usuario(user_id, nuevo_rol_id=2)
    return redirect(url_for('admin.lista_usuarios'))


@admin_bp.route('/usuarios/editar/<int:user_id>', methods=['GET'])
#@login_required
def admin_editar_usuario(user_id):
    """Muestra el formulario de edición para un usuario específico."""
    usuario = obtener_usuario_por_id(user_id)
    if usuario is None:
        abort(404)
    roles = listar_roles()
    sectores = listar_sectores()
    return render_template('admin/form_usuario.html', usuario=usuario, roles=roles, sectores=sectores)


@admin_bp.route('/usuarios/editar/<int:user_id>', methods=['POST'])
# @login_required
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
    errores = {}

    # Validaciones básicas de edición
    if not datos.get('nombre', '').strip():
        errores['nombre'] = "El nombre es obligatorio."
    if not datos.get('apellido', '').strip():
        errores['apellido'] = "El apellido es obligatorio."
    if '@' not in datos.get('email', ''):
        errores['email'] = "El correo electrónico debe contener @."
    if not re.match(r'^\d{7,8}$', datos.get('dni', '')):
        errores['dni'] = "El DNI debe tener 7 u 8 números."

    contrasena = datos.get('contrasena', '')
    if contrasena and contrasena != datos.get('confirmar_contrasena', ''):
        errores['contrasena'] = "Las contraseñas nuevas no coinciden."

    if errores:
        return render_template('admin/form_usuario.html', usuario=usuario, roles=roles, sectores=sectores, errores=errores), 400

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
        flash('Error al actualizar en el servicio.', 'error')
        return render_template('admin/form_usuario.html', usuario=usuario, roles=roles, sectores=sectores), 400

    logger.info(
        "Editar usuario actor_id=%s actor_email=%s target_user_id=%d campos_cambiados=%s",
        actor_id, actor_email, user_id, campos_cambiados
    )

    flash('Usuario actualizado correctamente.', 'success')
    return redirect(url_for('admin.lista_usuarios'))


@admin_bp.route('/usuarios/eliminar/<int:user_id>', methods=['POST'])
# @login_required
def eliminar_usuario(user_id):
    """Elimina un usuario específico del sistema."""
    logger = logging.getLogger(__name__)
    actor_id = session.get('user_id')
    actor_email = session.get('email', 'desconocido')

    usuario = db.session.query(Usuarios).get(user_id)
    if usuario:
        try:
            db.session.delete(usuario)
            db.session.commit()
            flash('Usuario eliminado definitivamente.', 'success')
            logger.info(
                "Eliminar usuario actor_id=%s actor_email=%s target_user_id=%d",
                actor_id, actor_email, user_id
            )
        except Exception as e:
            db.session.rollback()
            flash('No se puede eliminar el usuario porque tiene registros asociados.', 'error')
    else:
        flash('El usuario no existe.', 'error')
        
    return redirect(url_for('admin.lista_usuarios'))


@admin_bp.route('/ajustes', methods=['GET'])
@login_required
@admin_permission_required('ajustes', 'ver')
def ajustes_form():
    """Muestra el formulario de ajustes del sistema."""
    ajustes = obtener_ajustes()
    return render_template('admin/ajustes.html', ajustes=ajustes)


@admin_bp.route('/ajustes', methods=['POST'])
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
    except ValueError as e:
        flash(str(e), 'error')
        ajustes = obtener_ajustes()
        return render_template('admin/ajustes.html', ajustes=ajustes), 400
    except Exception:
        flash('Error interno al guardar los ajustes.', 'error')
        return redirect(url_for('admin.ajustes_form'))

    return redirect(url_for('admin.ajustes_form'))


@admin_bp.route('/cupos')
@login_required
@admin_permission_required('cupos', 'ver')
def lista_cupos():
    """Muestra la lista de cupos con paginación y filtros."""
    filtros = request.args.to_dict()
    
    try:
        pagina = int(request.args.get('page', 1))
        if pagina < 1:
            pagina = 1
    except ValueError:
        pagina = 1
    
    cupos, total, pagina_actual, total_paginas = service_listar_cupos(filtros, pagina)
    
    sectores = listar_sectores()
    
    return render_template(
        'admin/cupos.html',
        cupos=cupos,
        sectores=sectores,
        filtros_activos=filtros,
        pagina_actual=pagina_actual,
        total_paginas=total_paginas,
    )


@admin_bp.route('/cupos/crear', methods=['GET'])
@login_required
@admin_permission_required('cupos', 'crear')
def admin_crear_cupo_form():
    """Muestra el formulario para crear un nuevo cupo."""
    sectores_activos = [s for s in listar_sectores() if s.activo]
    return render_template('admin/form_cupo.html', cupo=None, sectores=sectores_activos, errores={})


@admin_bp.route('/cupos/crear', methods=['POST'])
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
        for err in errores:
            flash(err.mensaje, 'error')
        return render_template('admin/form_cupo.html', cupo=None, sectores=sectores_activos, errores={}), 400

    logger.info(
        "Crear cupo actor_id=%s actor_email=%s cupo_id=%d sector_id=%s tipo_comida=%s cantidad=%s",
        actor_id, actor_email, cupo_creado.id,
        datos.get('sector_id'), datos.get('tipo_comida'), datos.get('cantidad')
    )

    flash('Cupo creado exitosamente.', 'success')
    return redirect(url_for('admin.lista_cupos'))


@admin_bp.route('/cupos/editar/<int:cupo_id>', methods=['GET'])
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


@admin_bp.route('/cupos/editar/<int:cupo_id>', methods=['POST'])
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
        for err in errores:
            flash(err.mensaje, 'error')
        return render_template('admin/form_cupo.html', cupo=cupo, sectores=sectores, errores={}), 400

    logger.info(
        "Editar cupo actor_id=%s actor_email=%s cupo_id=%d campos_cambiados=%s",
        actor_id, actor_email, cupo_id, campos_cambiados
    )

    flash('Cupo actualizado correctamente.', 'success')
    return redirect(url_for('admin.lista_cupos'))


@admin_bp.route('/cupos/eliminar/<int:cupo_id>', methods=['POST'])
@login_required
@admin_permission_required('cupos', 'eliminar')
def admin_eliminar_cupo(cupo_id):
    """Elimina un cupo específico del sistema."""
    logger = logging.getLogger(__name__)
    actor_id = session.get('user_id')
    actor_email = session.get('email', 'desconocido')

    ok, errores = service_eliminar_cupo(cupo_id)

    if not ok:
        for err in errores:
            flash(err.mensaje, 'error')
    else:
        flash('Cupo eliminado correctamente.', 'success')
        logger.info(
            "Eliminar cupo actor_id=%s actor_email=%s cupo_id=%d",
            actor_id, actor_email, cupo_id
        )

    return redirect(url_for('admin.lista_cupos'))
