from flask import Blueprint, render_template, request, flash, redirect, url_for, abort
from datetime import date
import math
from src.core.services.personal_service import listar_personal, obtener_personal_por_id, crear_personal, eliminar_o_desactivar_personal, actualizar_personal, importar_personal_csv
from src.core.Repository.sectores_repository import listar_sectores
from src.core.Repository.tipos_personal_repository import listar_tipos_personal
from src.core.Repository.menu_repository import listar_tipos_menu
from src.core.services.session_service import login_required
from src.core.services.permisos_service import admin_permission_required
from src.core.Repository.ajuste_repository import obtener_ajustes

bp = Blueprint('personal', __name__, url_prefix='/personal')

@bp.get('/')
@login_required
@admin_permission_required('personal', 'ver')
def index():
    # 1. Capturamos los filtros limpios de la URL para reinsertarlos en el HTML y la paginación
    filtros_activos = request.args.to_dict()

    # 1. Capturamos la página actual de la URL
    try:
        page = int(request.args.get('page', 1))
        if page < 1:
            page = 1
    except ValueError:
        page = 1

    # Definir la cantidad de elementos por página (dinámico o fijo)
    ajustes = obtener_ajustes() 
    POR_PAGINA = ajustes.items_por_pagina if ajustes else 10

    # 2. Extraer parámetros de búsqueda de la URL
    dni = request.args.get('dni', type=str)
    nombre = request.args.get('nombre', type=str)
    sector_id = request.args.get('sector', type=int)
    tipo_personal_id = request.args.get('tipo_personal', type=int)
    
    # Parámetros opcionales de ordenamiento
    order_by = request.args.get('sort', 'apellido_nombre', type=str)
    order_dir = request.args.get('order', 'asc', type=str)

    # Manejo del booleano para 'activo'
    estado = request.args.get('estado', type=str)
    activo = None
    if estado:
        estado_clean = estado.strip().lower()
        if estado_clean in ['activo', '1', 'true']:
            activo = True
        elif estado_clean in ['inactivo', '0', 'false']:
            activo = False

    # 3. Llamada al repositorio (actualizado con los nombres de parámetros y retorno)
    lista, total = listar_personal(
        pagina_actual=page,
        por_pagina=POR_PAGINA,
        dni=dni,
        nombre_o_apellido=nombre,
        sector_id=sector_id,
        tipo_personal_id=tipo_personal_id,
        activo=activo,
        order_by=order_by,
        order_dir=order_dir
    )

    # 4. Cálculo de total de páginas para la paginación del HTML
    total_paginas = math.ceil(total / POR_PAGINA) if total > 0 else 1

    # 5. Cargar datos auxiliares para los select de filtros
    sectores = listar_sectores()
    tipos_personal = listar_tipos_personal()
    tipos_menu = listar_tipos_menu()

    return render_template(
        'personal/index.html', 
        personas=lista,                       # Pasamos las instancias directas de SQLAlchemy
        sectores=sectores,
        tipos_personal=tipos_personal,
        tipos_menu=tipos_menu,
        pagina_actual=page,                  # Requerido por la paginación
        total_paginas=total_paginas,          # Requerido por la paginación
        total=total,
        filtros_activos=filtros_activos       # Mantiene los selects e inputs seleccionados
    )
@bp.route("/nuevo", methods=["GET", "POST"])
@login_required
@admin_permission_required('personal', 'crear')
def nuevo():
    errores = {}
    if request.method == "POST":
        payload = {
            "dni": request.form.get("dni"),
            "nombre": request.form.get("nombre"),
            "apellido": request.form.get("apellido"),
            "staff_type_id": request.form.get("tipo_personal_id", type=int),
            "menu_type_id": request.form.get("tipo_menu_id", type=int),
            "sector_id": request.form.get("sector_id", type=int),
        }

        exito, persona, errores = crear_personal(payload)

        if exito:
            flash("Personal creado exitosamente.", "success")
            return redirect(url_for("personal.index"))

        # Si hay errores de validación en el dominio, se notifican al usuario
        for campo, mensaje in errores.items():
            flash(f"Error en {campo}: {mensaje}", "danger")

    # Delegación completa a los repositorios correspondientes
    # Delegación completa a los repositorios correspondientes 

    tipos_personal = listar_tipos_personal()
    tipos_menu = listar_tipos_menu()
    sectores = listar_sectores()

    return render_template(
        "personal/form.html",
        persona={},
        errores=errores,
        tipos_personal=tipos_personal,
        tipos_menu=tipos_menu,
        sectores=sectores,
    )

@bp.route("/<int:person_id>/editar", methods=["GET", "POST"])
@login_required
@admin_permission_required('personal', 'editar')
def editar(person_id):
    errores = {}

    
    # Desempaquetamos la tupla (persona, error)
    persona, error = obtener_personal_por_id(person_id) 
    if not persona:
        abort(404)

    if request.method == "POST":
        payload = {
            "dni": request.form.get("dni"),
            "nombre": request.form.get("nombre"),
            "apellido": request.form.get("apellido"),
            "staff_type_id": request.form.get("tipo_personal_id", type=int),
            "menu_type_id": request.form.get("tipo_menu_id", type=int),
            "sector_id": request.form.get("sector_id", type=int),
            "is_active": "activo" in request.form,
        }

        exito, persona_act, errores = actualizar_personal(person_id, payload)

        if exito:
            flash("Personal actualizado correctamente.", "success")
            return redirect(url_for("personal.index"))

        for campo, mensaje in errores.items():
            flash(f"Error en {campo}: {mensaje}", "danger")

    tipos_personal = listar_tipos_personal()
    tipos_menu = listar_tipos_menu()
    sectores = listar_sectores()

    return render_template(
        "personal/form.html",
        persona=persona, # Ahora es el objeto Personal directo y form.html detecta persona.id
        persona=persona,  # Ahora es el objeto Personal directo y form.html detecta persona.id
        errores=errores,
        tipos_personal=tipos_personal,
        tipos_menu=tipos_menu,
        sectores=sectores,
    )


@bp.post("/<int:person_id>/eliminar")
@login_required
@admin_permission_required('personal', 'eliminar')
def eliminar(person_id):
    exito, accion, mensaje = eliminar_o_desactivar_personal(person_id)
    
    if exito:
        flash(mensaje, "info" if accion == "desactivado" else "success")
    else:
        flash(mensaje, "danger")

    return redirect(url_for("personal.index"))

@bp.post("/importar-csv")
@login_required
def importar_csv():
    file = request.files.get("archivo_csv")

    if not file or not file.filename.endswith(".csv"):
        flash("Debe seleccionar un archivo CSV válido.", "danger")
        return redirect(url_for("personal.index"))

    reporte = importar_personal_csv(file.stream)

    flash(
        f"Importación masiva finalizada. Registros procesados: {reporte['procesados']}, "
        f"Exitosos: {reporte['importados']}, Rechazados: {reporte['rechazados_cant']}.",
        "info",
    )

    if reporte["rechazados_cant"] > 0:
        for err in reporte["errores_detalle"]:
            flash(f"Fila {err['fila']} (DNI {err['dni']}): {err['error']}", "warning")

    return redirect(url_for("personal.index"))