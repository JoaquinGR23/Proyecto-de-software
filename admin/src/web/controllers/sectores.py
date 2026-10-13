from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from src.core.Repository.sectores_repository import (
    listar_jefes_servicio,
    listar_sectores,
    obtener_sector_por_id,
)
from src.core.services import sectores_service as service
from src.core.services.permisos_service import admin_permission_required
from src.core.services.session_service import login_required
import math
from src.core.Repository.ajuste_repository import obtener_ajustes
from src.core.Repository.sectores_repository import buscar_sectores
from src.core.validations import validaciones_sectores as validaciones

sectores_bp = Blueprint("sectores", __name__, url_prefix="/admin/sectores")


@sectores_bp.get("/")
@login_required
@admin_permission_required("sectores", "ver")
def listado():
    """Lista sectores con búsqueda, orden y paginación (máx. 25 por página)."""
    filtros = validaciones.normalizar_filtros(request.args)
    ajustes = obtener_ajustes()
    por_pagina = min(ajustes.items_por_pagina if ajustes else 10, validaciones.POR_PAGINA_MAX)

    sectores, total = buscar_sectores(por_pagina=por_pagina, **filtros)
    total_paginas = max(math.ceil(total / por_pagina), 1)

    return render_template(
        "admin/sectores.html",
        sectores=sectores,
        jefes=listar_jefes_servicio(),
        filtros=filtros,
        filtros_url={k: v for k, v in request.args.items() if k != "page"},
        pagina_actual=filtros["pagina"],
        total_paginas=total_paginas,
        total=total,
    )

@sectores_bp.get("/nuevo")
@login_required
@admin_permission_required("sectores", "crear")
def nuevo():
    """Muestra el formulario de alta."""
    return render_template("admin/form_sector.html", sector=None, jefes=listar_jefes_servicio())


@sectores_bp.post("/nuevo")
@login_required
@admin_permission_required("sectores", "crear")
def crear():
    """Procesa el alta de un sector y la asociación de sus Jefes."""
    datos = request.form.to_dict()
    datos["jefes"] = request.form.getlist("jefes", type=int)
    ok, _, errores = service.registrar_sector(datos)
    if not ok:
        return render_template(
            "admin/form_sector.html", sector=None, datos=datos, errores=errores,
            jefes=listar_jefes_servicio(),
        ), 400
    flash("Sector registrado correctamente.", "success")
    return redirect(url_for("sectores.listado"))


@sectores_bp.get("/<int:sector_id>/editar")
@login_required
@admin_permission_required("sectores", "editar")
def editar(sector_id):
    """Muestra el formulario de edición."""
    sector = obtener_sector_por_id(sector_id)
    if sector is None:
        abort(404)
    return render_template("admin/form_sector.html", sector=sector, jefes=listar_jefes_servicio())


@sectores_bp.post("/<int:sector_id>/editar")
@login_required
@admin_permission_required("sectores", "editar")
def actualizar(sector_id):
    """Procesa la edición de un sector y de sus Jefes."""
    sector = obtener_sector_por_id(sector_id)
    if sector is None:
        abort(404)
    datos = request.form.to_dict()
    datos["activo"] = "activo" in request.form  # un checkbox sin marcar no viaja en el form
    datos["jefes"] = request.form.getlist("jefes", type=int)
    ok, _, errores = service.editar_sector(sector, datos)
    if not ok:
        return render_template(
            "admin/form_sector.html", sector=sector, datos=datos, errores=errores,
            jefes=listar_jefes_servicio(),
        ), 400
    flash("Sector actualizado correctamente.", "success")
    return redirect(url_for("sectores.listado"))


@sectores_bp.post("/<int:sector_id>/eliminar")
@login_required
@admin_permission_required("sectores", "eliminar")
def eliminar(sector_id):
    """Elimina un sector si no tiene registros asociados."""
    sector = obtener_sector_por_id(sector_id)
    if sector is None:
        abort(404)
    ok, mensaje = service.eliminar_sector(sector)
    flash(mensaje, "success" if ok else "error")
    return redirect(url_for("sectores.listado"))