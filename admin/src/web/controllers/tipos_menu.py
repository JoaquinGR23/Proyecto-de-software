import math
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from src.core.Repository import menu_repository as repo
from src.core.Repository.ajuste_repository import obtener_ajustes
from src.core.services import tipo_menu_service as service
from src.core.services.permisos_service import admin_permission_required
from src.core.services.session_service import login_required

tipos_menu_bp = Blueprint("tipos_menu", __name__, url_prefix="/admin/tipos-menu")


@tipos_menu_bp.get("/")
@login_required
@admin_permission_required("tipos_menu", "ver")
def listado():
    """Lista los tipos de menú con búsqueda por nombre y paginación (máx. 25)."""
    filtros = service.normalizar_filtros(request.args)
    ajustes = obtener_ajustes()
    por_pagina = min(ajustes.items_por_pagina if ajustes else 10, service.POR_PAGINA_MAX)

    tipos, total = repo.buscar_tipos_menu(
        nombre=filtros["nombre"], pagina=filtros["pagina"], por_pagina=por_pagina
    )
    return render_template(
        "admin/tipos_menu.html",
        tipos=tipos,
        cantidades=repo.contar_personal_por_tipo(),
        filtros=filtros,
        filtros_url={k: v for k, v in request.args.items() if k != "page"},
        pagina_actual=filtros["pagina"],
        total_paginas=max(math.ceil(total / por_pagina), 1),
        total=total,
    )


@tipos_menu_bp.get("/nuevo")
@login_required
@admin_permission_required("tipos_menu", "crear")
def nuevo():
    """Muestra el formulario de alta."""
    return render_template("admin/form_tipo_menu.html", tipo=None, datos={}, errores={})


@tipos_menu_bp.post("/nuevo")
@login_required
@admin_permission_required("tipos_menu", "crear")
def crear():
    """Procesa el alta de un tipo de menú."""
    datos = request.form.to_dict()
    tipo, errores = service.registrar_tipo_menu(datos)
    if errores:
        return render_template(
            "admin/form_tipo_menu.html", tipo=None, datos=datos, errores=errores
        ), 400
    flash(f"Tipo de menú \"{tipo.nombre}\" creado correctamente.", "success")
    return redirect(url_for("tipos_menu.listado"))


@tipos_menu_bp.get("/<int:tipo_id>/editar")
@login_required
@admin_permission_required("tipos_menu", "editar")
def editar(tipo_id):
    """Muestra el formulario de edición."""
    tipo = repo.obtener_tipo_menu_por_id(tipo_id)
    if not tipo:
        abort(404)
    return render_template("admin/form_tipo_menu.html", tipo=tipo, datos={}, errores={})


@tipos_menu_bp.post("/<int:tipo_id>/editar")
@login_required
@admin_permission_required("tipos_menu", "editar")
def actualizar(tipo_id):
    """Procesa la edición de un tipo de menú."""
    tipo = repo.obtener_tipo_menu_por_id(tipo_id)
    if not tipo:
        abort(404)
    datos = request.form.to_dict()
    _, errores = service.editar_tipo_menu(tipo, datos)
    if errores:
        return render_template(
            "admin/form_tipo_menu.html", tipo=tipo, datos=datos, errores=errores
        ), 400
    flash("Tipo de menú actualizado correctamente.", "success")
    return redirect(url_for("tipos_menu.listado"))


@tipos_menu_bp.post("/<int:tipo_id>/eliminar")
@login_required
@admin_permission_required("tipos_menu", "eliminar")
def eliminar(tipo_id):
    """Elimina un tipo de menú si no está en uso."""
    tipo = repo.obtener_tipo_menu_por_id(tipo_id)
    if not tipo:
        abort(404)
    ok, mensaje = service.eliminar_tipo_menu(tipo)
    flash(mensaje, "success" if ok else "error")
    return redirect(url_for("tipos_menu.listado"))