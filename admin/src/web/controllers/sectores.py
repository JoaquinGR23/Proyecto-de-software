from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from src.core.Repository.sectores_repository import listar_sectores, obtener_sector_por_id
from src.core.services import sectores_service as service
from src.core.services.permisos_service import admin_permission_required
from src.core.services.session_service import login_required

sectores_bp = Blueprint("sectores", __name__, url_prefix="/admin/sectores")


def _sector_o_404(sector_id: int):
    """Devuelve el sector o responde 404 si no existe."""
    sector = obtener_sector_por_id(sector_id)
    if sector is None:
        abort(404)
    return sector


@sectores_bp.get("/")
@login_required
@admin_permission_required("sectores", "ver")
def listado():
    """Lista los sectores."""
    return render_template("admin/sectores.html", sectores=listar_sectores())


@sectores_bp.get("/nuevo")
@login_required
@admin_permission_required("sectores", "crear")
def nuevo():
    """Muestra el formulario de alta."""
    return render_template("admin/form_sector.html", sector=None)


@sectores_bp.post("/nuevo")
@login_required
@admin_permission_required("sectores", "crear")
def crear():
    """Procesa el alta de un sector."""
    datos = request.form.to_dict()
    ok, _, errores = service.registrar_sector(datos)
    if not ok:
        return render_template(
            "admin/form_sector.html", sector=None, datos=datos, errores=errores
        ), 400
    flash("Sector registrado correctamente.", "success")
    return redirect(url_for("sectores.listado"))


@sectores_bp.get("/<int:sector_id>/editar")
@login_required
@admin_permission_required("sectores", "editar")
def editar(sector_id):
    """Muestra el formulario de edición."""
    return render_template("admin/form_sector.html", sector=_sector_o_404(sector_id))


@sectores_bp.post("/<int:sector_id>/editar")
@login_required
@admin_permission_required("sectores", "editar")
def actualizar(sector_id):
    """Procesa la edición de un sector."""
    sector = _sector_o_404(sector_id)
    datos = request.form.to_dict()
    datos["activo"] = "activo" in request.form  # un checkbox sin marcar no viaja en el form
    ok, _, errores = service.editar_sector(sector, datos)
    if not ok:
        return render_template(
            "admin/form_sector.html", sector=sector, datos=datos, errores=errores
        ), 400
    flash("Sector actualizado correctamente.", "success")
    return redirect(url_for("sectores.listado"))


@sectores_bp.post("/<int:sector_id>/eliminar")
@login_required
@admin_permission_required("sectores", "eliminar")
def eliminar(sector_id):
    """Elimina un sector si no tiene registros asociados."""
    ok, mensaje = service.eliminar_sector(_sector_o_404(sector_id))
    flash(mensaje, "success" if ok else "error")
    return redirect(url_for("sectores.listado"))