import math
from datetime import date
import logging

from flask import (
    Blueprint,
    abort,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from src.core.services.ajuste_service import obtener_items_por_pagina
from src.core.Repository.menu_repository import listar_tipos_menu
from src.core.Repository.sectores_repository import listar_sectores
from src.core.Repository.tipos_personal_repository import listar_tipos_personal
from src.core.services.permisos_service import admin_permission_required
from src.core.services.personal_service import (
    actualizar_personal,
    crear_personal,
    eliminar_o_desactivar_personal,
    activar_personal,
    importar_personal_csv,
    listar_personal,
    obtener_personal_por_id,
)
from src.core.services.session_service import login_required

bp = Blueprint("personal", __name__, url_prefix="/personal")


@bp.get("/")
@login_required
@admin_permission_required("personal", "ver")
def index():
    """Muestra el listado paginado y filtrado de personal con opciones de ordenamiento."""

    filtros_activos = request.args.to_dict()

    try:
        page = int(request.args.get("page", 1))
        if page < 1:
            page = 1
    except ValueError:
        page = 1

    POR_PAGINA = obtener_items_por_pagina()

    dni = request.args.get("dni", type=str)
    nombre = request.args.get("nombre", type=str)
    sector_id = request.args.get("sector", type=int)
    tipo_personal_id = request.args.get("tipo_personal", type=int)

    order_by = request.args.get("sort", "apellido_nombre", type=str)
    order_dir = request.args.get("order", "asc", type=str)

    estado = request.args.get("estado", type=str)
    activo = None
    if estado:
        estado_clean = estado.strip().lower()
        if estado_clean in ["activo", "1", "true"]:
            activo = True
        elif estado_clean in ["inactivo", "0", "false"]:
            activo = False

    lista, total = listar_personal(
        pagina_actual=page,
        por_pagina=POR_PAGINA,
        dni=dni,
        nombre_o_apellido=nombre,
        sector_id=sector_id,
        tipo_personal_id=tipo_personal_id,
        activo=activo,
        order_by=order_by,
        order_dir=order_dir,
    )

    total_paginas = math.ceil(total / POR_PAGINA) if total > 0 else 1

    sectores = listar_sectores()
    tipos_personal = listar_tipos_personal()
    tipos_menu = listar_tipos_menu()

    return render_template(
        "personal/index.html",
        personas=lista,
        sectores=sectores,
        tipos_personal=tipos_personal,
        tipos_menu=tipos_menu,
        pagina_actual=page,
        total_paginas=total_paginas,
        total=total,
        filtros_activos=filtros_activos,
    )


@bp.route("/nuevo", methods=["GET", "POST"])
@login_required
@admin_permission_required("personal", "crear")
def nuevo():
    """ Muestra y procesa el formulario para crear una nueva persona del personal """
    logger = logging.getLogger(__name__)

    errores = {}
    if request.method == "POST":
        payload = {
            "dni": request.form.get("dni"),
            "nombre": request.form.get("nombre"),
            "apellido": request.form.get("apellido"),
            "tipo_personal_id": request.form.get("tipo_personal_id", type=int),
            "tipo_menu_id": request.form.get("tipo_menu_id", type=int),
            "sector_id": request.form.get("sector_id", type=int),
        }

        exito, persona, errores = crear_personal(payload)

        if exito:
            logger.info(
                "Crear personal actor_id=%s persona_id=%d sector_id=%s tipo_personal_id=%s",
                session.get('user_id', 'desconocido'), persona.id,
                payload.get('sector_id'), payload.get('tipo_personal_id')
            )
            flash("Personal creado exitosamente.", "success")
            return redirect(url_for("personal.index"))

        # Muestra el detalle exacto de lo que falló
        detalle_errores = " | ".join(errores.values())
        flash(f"Error al registrar: {detalle_errores}", "error")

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
@admin_permission_required("personal", "editar")
def editar(person_id):
    """ Muestra y procesa el formulario para modificar una persona del personal """

    logger = logging.getLogger(__name__)

    errores = {}

    persona, error = obtener_personal_por_id(person_id)
    if not persona:
        abort(404)

    if request.method == "POST":
        payload = {
            "dni": request.form.get("dni"),
            "nombre": request.form.get("nombre"),
            "apellido": request.form.get("apellido"),
            "tipo_personal_id": request.form.get("tipo_personal_id", type=int),
            "tipo_menu_id": request.form.get("tipo_menu_id", type=int),
            "sector_id": request.form.get("sector_id", type=int),
        }

        # Determinar campos que realmente cambiaron (comparando valor anterior vs nuevo)
        campos_cambiados = []
        campos_comparar = {
            'dni': ('dni', str),
            'nombre': ('nombre', str),
            'apellido': ('apellido', str),
            'tipo_personal_id': ('tipo_personal_id', int),
            'tipo_menu_id': ('tipo_menu_id', int),
            'sector_id': ('sector_id', int),
        }

        for campo_form, (attr, caster) in campos_comparar.items():
            if campo_form in payload:
                valor_nuevo = caster(payload[campo_form]) if payload[campo_form] is not None else None
                valor_actual = getattr(persona, attr, None)
                if valor_nuevo != valor_actual:
                    campos_cambiados.append(campo_form)

        exito, persona_act, errores = actualizar_personal(person_id, payload)

        if exito:
            logger.info(
                "Editar personal actor_id=%s actor_email=%s persona_id=%d campos_cambiados=%s",
                session.get('user_id', 'desconocido'), session.get('email', 'desconocido'), person_id, campos_cambiados
            )
            flash("Personal actualizado correctamente.", "success")
            return redirect(url_for("personal.index"))

        # Muestra el detalle exacto de lo que falló
        detalle_errores = " | ".join(errores.values())
        flash(f"Error al actualizar: {detalle_errores}", "error")

    tipos_personal = listar_tipos_personal()
    tipos_menu = listar_tipos_menu()
    sectores = listar_sectores()

    return render_template(
        "personal/form.html",
        persona=persona,
        errores=errores,
        tipos_personal=tipos_personal,
        tipos_menu=tipos_menu,
        sectores=sectores,
    )


@bp.post("/<int:person_id>/eliminar")
@login_required
@admin_permission_required("personal", "eliminar")
def eliminar(person_id):
    """ Procesa la eliminación o desactivación de una persona del personal """

    logger = logging.getLogger(__name__)

    exito, accion, mensaje = eliminar_o_desactivar_personal(person_id)

    if exito:
        logger.info(
            "Eliminar/Desactivar personal actor_id=%s persona_id=%d accion=%s",
            session.get('user_id', 'desconocido'), person_id, accion
        )
        flash(mensaje, "info" if accion == "desactivado" else "success")
    else:
        flash(mensaje, "error")

    return redirect(url_for("personal.index"))

@bp.post("/<int:person_id>/activar")
@login_required
@admin_permission_required("personal", "editar")
def activar(person_id):
    """ Reactiva a una persona del personal que estaba inactiva """
    logger = logging.getLogger(__name__)

    exito, tipo, resultado = activar_personal(person_id)

    if exito:
        logger.info(
            "Activar personal actor_id=%s persona_id=%d",
            session.get('user_id', 'desconocido'), person_id
        )
        flash("Personal activado correctamente.", "success")
    else:
        flash(resultado, "error")

    return redirect(url_for("personal.index"))


@bp.post("/importar-csv")
@login_required
@admin_permission_required("personal", "crear")
def importar_csv():
    """ Recibe y procesa un archivo CSV para la carga masiva del personal.

    Valida que el archivo sea CSV con las columnas esperadas antes de procesar.
    Columnas requeridas: dni, nombre, apellido, tipo_personal_id, sector_id, tipo_menu_id
    """
    logger = logging.getLogger(__name__)

    file = request.files.get("archivo_csv")

    if not file or not file.filename.endswith(".csv"):
        logger.warning("Importar CSV fallo actor_id=%s motivo=archivo_no_csv", session.get('user_id', 'desconocido'))
        flash("Debe seleccionar un archivo CSV válido.", "error")
        return redirect(url_for("personal.index"))

    # Validar columnas del CSV
    try:
        import csv
        import io
        stream = io.StringIO(file.stream.read().decode('utf-8'))
        reader = csv.DictReader(stream)
        columnas_requeridas = {'dni', 'nombre', 'apellido', 'tipo_personal', 'sector', 'tipo_menu'}
        if not columnas_requeridas.issubset(set(reader.fieldnames or [])):
            faltantes = columnas_requeridas - set(reader.fieldnames or [])
            logger.warning(
                "Importar CSV fallo actor_id=%s motivo=columnas_faltantes faltantes=%s",
                session.get('user_id', 'desconocido'), faltantes
            )
            flash(f"El CSV no tiene las columnas requeridas. Faltan: {', '.join(sorted(faltantes))}", "error")
            return redirect(url_for("personal.index"))
        # Rebobinar stream para procesar
        file.stream.seek(0)
    except UnicodeDecodeError:
        logger.warning("Importar CSV fallo actor_id=%s motivo=codificacion_invalida", session.get('user_id', 'desconocido'))
        flash("El archivo CSV debe estar codificado en UTF-8.", "error")
        return redirect(url_for("personal.index"))
    except Exception as e:
        logger.warning("Importar CSV fallo actor_id=%s motivo=formato_invalido error=%s", session.get('user_id', 'desconocido'), type(e).__name__)
        flash("El archivo CSV no tiene un formato válido.", "error")
        return redirect(url_for("personal.index"))

    reporte = importar_personal_csv(file.stream)

    logger.info(
        "Importar CSV personal actor_id=%s procesados=%d importados=%d rechazados=%d",
        session.get('user_id', 'desconocido'),
        reporte.get('procesados', 0),
        reporte.get('importados', 0),
        reporte.get('rechazados_cant', 0)
    )

    # Si todo se rechazó o hubo error crítico
    if reporte["importados"] == 0 and reporte["procesados"] > 0:
        flash(
            f"La importación falló completamente. Procesados: {reporte['procesados']}, "
            f"Exitosos: 0, Rechazados: {reporte['rechazados_cant']}.",
            "error",
        )
    else:
        # Mensaje informativo general
        flash(
            f"Importación masiva finalizada. Procesados: {reporte['procesados']}, "
            f"Exitosos: {reporte['importados']}, Rechazados: {reporte['rechazados_cant']}.",
            "info",
        )

    # Las filas rechazadas se envían como 'error' para mostrarse en rojo
    if reporte["rechazados_cant"] > 0:
        for err in reporte["errores_detalle"]:
            flash(
                f"Fila {err['fila']} (DNI {err['dni']}): {err['error']}", "error"
            )

    return redirect(url_for("personal.index"))