import logging

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask import session

from src.core.services.validaciones import calcular_total_paginas
from src.core.services.ajuste_service import obtener_items_por_pagina
from src.core.Repository.sectores_repository import (
    buscar_sectores,
    listar_jefes_servicio,
    obtener_sector_por_id,
)
from src.core.services import sectores_service as service
from src.core.services.permisos_service import admin_permission_required
from src.core.services.session_service import login_required


sectores_bp = Blueprint("sectores", __name__, url_prefix="/admin/sectores")


@sectores_bp.get("/")
@login_required
@admin_permission_required("sectores", "ver")
def listado():
    """Lista sectores con búsqueda, orden y paginación (máx. 25 por página)."""
    filtros = service.normalizar_filtros(request.args)
    por_pagina = obtener_items_por_pagina()

    sectores, total = buscar_sectores(por_pagina=por_pagina, **filtros)
    total_paginas = calcular_total_paginas(total, por_pagina)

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
    """Muestra el formulario de alta filtrando solo jefes disponibles."""
    # Filtramos para dejar solo los jefes que NO tienen un sector asignado
    jefes_disponibles = [j for j in listar_jefes_servicio() if j.sector_id is None]
    
    return render_template("admin/form_sector.html", sector=None, jefes=jefes_disponibles)

@sectores_bp.post("/nuevo")
@login_required
@admin_permission_required("sectores", "crear")
def crear():
    """Procesa el alta de un sector y la asociación de sus Jefes."""
    logger = logging.getLogger(__name__)

    datos = request.form.to_dict()
    datos["jefes"] = request.form.getlist("jefes", type=int)
    ok, sector_creado, errores = service.registrar_sector(datos)
    if not ok:
        return render_template(
            "admin/form_sector.html", sector=None, datos=datos, errores=errores,
            jefes=listar_jefes_servicio(),
        ), 400

    logger.info(
        "Crear sector actor_id=%s actor_email=%s sector_id=%d nombre=%s activo=%s",
        session.get('user_id', 'desconocido'), session.get('email', 'desconocido'),
        sector_creado.id, sector_creado.nombre, sector_creado.activo
    )

    flash("Sector registrado correctamente.", "success")
    return redirect(url_for("sectores.listado"))

@sectores_bp.get("/<int:sector_id>/editar")
@login_required
@admin_permission_required("sectores", "editar")
def editar(sector_id):
    """Muestra el formulario de edición incluyendo jefes disponibles y los propios del sector."""
    sector = obtener_sector_por_id(sector_id)
    if sector is None:
        abort(404)
        
    # Filtramos: dejamos jefes sin sector O que ya pertenezcan a este sector específico
    jefes_validos = [
        j for j in listar_jefes_servicio() 
        if j.sector_id is None or j.sector_id == sector_id
    ]
    
    return render_template("admin/form_sector.html", sector=sector, jefes=jefes_validos)

@sectores_bp.post("/<int:sector_id>/editar")
@login_required
@admin_permission_required("sectores", "editar")
def actualizar(sector_id):
    """Procesa la edición de un sector y de sus Jefes."""
    logger = logging.getLogger(__name__)

    sector = obtener_sector_por_id(sector_id)
    if sector is None:
        abort(404)
    datos = request.form.to_dict()
    datos["activo"] = "activo" in request.form  # un checkbox sin marcar no viaja en el form
    datos["jefes"] = request.form.getlist("jefes", type=int)

    # Determinar campos que realmente cambiaron (comparando valor anterior vs nuevo)
    campos_cambiados = []

    campos_comparar = {
        'nombre': ('nombre', str),
        'descripcion': ('descripcion', str),
        'activo': ('activo', lambda v: v == 'True' or v == 'true' or v == '1'),
    }

    for campo_form, (attr, caster) in campos_comparar.items():
        if campo_form in datos:
            valor_nuevo = caster(datos[campo_form]) if datos[campo_form] is not None else None
            valor_actual = getattr(sector, attr, None)
            if valor_nuevo != valor_actual:
                campos_cambiados.append(campo_form)

    # Jefes: comparar listas
    if 'jefes' in datos:
        jefes_nuevos = set(datos['jefes'])
        jefes_actuales = set(j.id for j in sector.jefes) if hasattr(sector, 'jefes') and sector.jefes else set()
        if jefes_nuevos != jefes_actuales:
            campos_cambiados.append('jefes')

    ok, _, errores = service.editar_sector(sector, datos)
    if not ok:
        return render_template(
            "admin/form_sector.html", sector=sector, datos=datos, errores=errores,
            jefes=listar_jefes_servicio(),
        ), 400

    logger.info(
        "Editar sector actor_id=%s actor_email=%s sector_id=%d campos_cambiados=%s",
        session.get('user_id', 'desconocido'), session.get('email', 'desconocido'), sector_id, campos_cambiados
    )

    flash("Sector actualizado correctamente.", "success")
    return redirect(url_for("sectores.listado"))


@sectores_bp.post("/<int:sector_id>/eliminar")
@login_required
@admin_permission_required("sectores", "eliminar")
def eliminar(sector_id):
    """Elimina un sector si no tiene registros asociados."""
    logger = logging.getLogger(__name__)

    sector = obtener_sector_por_id(sector_id)
    if sector is None:
        abort(404)
    ok, mensaje = service.eliminar_sector(sector)

    if ok:
        logger.info(
            "Eliminar sector actor_id=%s actor_email=%s sector_id=%d",
            session.get('user_id', 'desconocido'), session.get('email', 'desconocido'), sector_id
        )

    flash(mensaje, "success" if ok else "error")
    return redirect(url_for("sectores.listado"))