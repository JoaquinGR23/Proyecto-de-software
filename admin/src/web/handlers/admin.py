from flask import Blueprint, render_template, redirect, url_for
from src.core.database import db
from src.core.models.usuarios import Usuarios 
from src.web.handlers.session_status import is_authenticated
from flask import session,flash
#se importa la función obtener_todos_los_usuarios 
from src.core.Repository.usuarios_repository import (  
    listar_usuarios, 
    cambiar_rol_de_usuario, 
    crear_usuario
)


admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

@admin_bp.route('/dashboard')
def dashboard():
    if not is_authenticated(session):
        flash('Debes iniciar sesión para acceder al panel de administración', 'error')
        return redirect(url_for('auth.login'))
    lista_usuarios = listar_usuarios()
    return render_template('admin/dashboard.html', usuarios=lista_usuarios)

@admin_bp.route('/usuarios/crear', methods=['POST'])
def admin_crear_usuario():
    # En un formulario real usarías request.form.get()
    # Para probar rápido, hardcodeamos un usuario nuevo:
    nombre = "Juan"
    apellido = "Pérez"
    email = "juan.perez@hospital.com"
    
    crear_usuario(Usuarios(nombre=nombre, apellido=apellido, email=email))
    return redirect(url_for('admin.dashboard'))

@admin_bp.route('/usuarios/toggle/<int:user_id>', methods=['POST'])
def toggle_usuario(user_id):
    usuario = db.session.query(Usuarios).get(user_id)
    if usuario:
        usuario.activo = not usuario.activo
        db.session.commit()
    return redirect(url_for('admin.dashboard'))

@admin_bp.route('/usuarios/cambiar-rol/<int:user_id>', methods=['POST'])
def admin_cambiar_rol(user_id):
    # Por ejemplo, le asignamos el rol_id = 2 de forma directa para probar
    cambiar_rol_de_usuario(user_id, nuevo_rol_id=2)
    return redirect(url_for('admin.dashboard'))