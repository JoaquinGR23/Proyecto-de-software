from flask import Blueprint, render_template, redirect, url_for, request, flash, abort
from src.core.database import db
from src.core.models.usuarios import Usuarios 
#decoradores
from src.core.services.session_service import login_required
from src.core.services.permisos_service import permission_required

#se importa la función obtener_todos_los_usuarios 
from src.core.Repository.usuarios_repository import (  
    listar_usuarios, 
    cambiar_rol_de_usuario, 
    crear_usuario,
    obtener_usuario_por_id
)
from src.core.Repository.roles_repository import listar_roles
from src.core.Repository.sectores_repository import listar_sectores
from src.core.services.usuario_service import editar_usuario as service_editar_usuario


admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

@admin_bp.route('/dashboard')
@login_required
@permission_required('usuarios','ver') 
def dashboard():
    lista_usuarios = listar_usuarios()
    return render_template('admin/dashboard.html', usuarios=lista_usuarios)

@admin_bp.route('/usuarios/crear', methods=['POST'])
@login_required

def admin_crear_usuario():
    # En un formulario real usarías request.form.get()
    # Para probar rápido, hardcodeamos un usuario nuevo:
    nombre = "Juan"
    apellido = "Pérez"
    email = "juan.perez@hospital.com"
    
    crear_usuario(Usuarios(nombre=nombre, apellido=apellido, email=email))
    return redirect(url_for('admin.dashboard'))

@admin_bp.route('/usuarios/toggle/<int:user_id>', methods=['POST'])
@login_required

def toggle_usuario(user_id):
    usuario = db.session.query(Usuarios).get(user_id)
    if usuario:
        usuario.activo = not usuario.activo
        db.session.commit()
    return redirect(url_for('admin.dashboard'))

@admin_bp.route('/usuarios/cambiar-rol/<int:user_id>', methods=['POST'])
@login_required

def admin_cambiar_rol(user_id):
    # Por ejemplo, le asignamos el rol_id = 2 de forma directa para probar
    cambiar_rol_de_usuario(user_id, nuevo_rol_id=2)
    return redirect(url_for('admin.dashboard'))


@admin_bp.route('/usuarios/editar/<int:user_id>', methods=['GET'])
@login_required
def admin_editar_usuario(user_id):
    usuario = obtener_usuario_por_id(user_id)
    if usuario is None:
        abort(404)
    roles = listar_roles()
    sectores = listar_sectores()
    return render_template('admin/editar_usuario.html', usuario=usuario, roles=roles, sectores=sectores)


@admin_bp.route('/usuarios/editar/<int:user_id>', methods=['POST'])
@login_required
def admin_actualizar_usuario(user_id):
    usuario = obtener_usuario_por_id(user_id)
    if usuario is None:
        abort(404)

    datos = request.form.to_dict()
    usuario_actualizado, errores = service_editar_usuario(user_id, datos)

    if errores:
        for err in errores:
            flash(err, 'error')
        roles = listar_roles()
        sectores = listar_sectores()
        return render_template('admin/editar_usuario.html', usuario=usuario, roles=roles, sectores=sectores), 400

    flash('Usuario actualizado correctamente.', 'success')
    return redirect(url_for('admin.dashboard'))