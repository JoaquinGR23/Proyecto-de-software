"""Tests de la validacion de filtros y el armado de resumenes."""

from datetime import date

from src.core.services import resumen_service as rs


def test_validar_filtros_resumen_sin_argumentos_no_registra_errores():
    filtros, agrupar, errores = rs.validar_filtros_resumen({})
    assert filtros == {}
    assert agrupar == []
    assert errores == {}


def test_validar_filtros_resumen_rechaza_un_rango_de_fechas_invertido():
    args = {"fecha_desde": "2026-11-30", "fecha_hasta": "2026-11-01"}
    _, _, errores = rs.validar_filtros_resumen(args)
    assert errores == {"rango_fechas": "fecha_desde no puede ser posterior a fecha_hasta."}


def test_validar_filtros_resumen_normaliza_la_condicion_con_tilde():
    filtros, _, errores = rs.validar_filtros_resumen({"condicion": " EXCEPCIÓN "})
    assert filtros["condicion"] == "excepcion"
    assert errores == {}
