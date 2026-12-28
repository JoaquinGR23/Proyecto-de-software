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


def test_armar_resultado_calcula_el_total_general_y_formatea_fechas():
    filas = [
        {"periodo": date(2026, 11, 1), "pedidas": 3},
        {"periodo": date(2026, 11, 2), "pedidas": 4},
    ]
    resultado = rs._armar_resultado(
        {"fecha_desde": date(2026, 11, 1)}, ["periodo"], filas, ("pedidas",))
    assert resultado["data"][0]["periodo"] == "2026-11-01"
    assert resultado["filtros"]["fecha_desde"] == "2026-11-01"
    assert resultado["total_general"] == {"pedidas": 7}
    assert resultado["agrupar_por"] == ["periodo"]


def test_resumen_de_autorizaciones_calcula_la_diferencia(monkeypatch):
    filas = [{"sector": "Cocina", "pedidas": 10, "autorizadas": 7,
              "regulares": 5, "excepciones": 5, "residentes": 0}]
    monkeypatch.setattr(rs.repo, "resumen_autorizaciones", lambda filtros, agrupar: filas)
    args = {"fecha_desde": "2026-11-01", "fecha_hasta": "2026-11-30"}
    resultado, errores = rs.resumen_de_autorizaciones(args)
    assert errores is None
    assert resultado["data"][0]["diferencia"] == 3
    assert resultado["total_general"]["diferencia"] == 3
