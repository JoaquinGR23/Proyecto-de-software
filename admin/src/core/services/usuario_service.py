from src.core.database import db
from src.core.models.usuarios import Usuarios

#en esta carpeta irian las funciones que se encargan de la logica de negocio, es decir, las funciones que se encargan de interactuar con la base de datos y devolver los resultados a los controladores.

def crear_usuario_nuevo(nombre, apellido, email, contrasena="123456", dni='57671489',rol_id=1, sector_id=1):
    nuevo_usuario = Usuarios(
        nombre=nombre,
        apellido=apellido,
        email=email,
        dni=dni,
        contrasena_hash=f"hash_de_{contrasena}",  # Aquí deberías generar un hash real de la contraseña
        activo=True,       # Por defecto arranca activo
        rol_id=rol_id,     # Por defecto Administrador (ID 1)
        sector_id=sector_id # Por defecto Sector Prueba (ID 1)
    )
    
    #Lo agregamos a la sesión y guardamos en PostgreSQL
    db.session.add(nuevo_usuario)
    db.session.commit()
    return nuevo_usuario

def obtener_todos_los_usuarios():
    return db.session.query(Usuarios).all()

def cambiar_rol_de_usuario(user_id, nuevo_rol_id):
    # Buscamos al usuario en PostgreSQL
    usuario = db.session.query(Usuarios).get(user_id)
    if usuario:
        # Le cambiamos el rol al ID que queramos
        usuario.rol_id = nuevo_rol_id  
        db.session.commit()
        return usuario
    return None