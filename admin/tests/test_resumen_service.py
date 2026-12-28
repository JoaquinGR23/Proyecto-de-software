"""Tests de la validacion de filtros y el armado de resumenes."""

from datetime import date

from src.core.services import resumen_service as rs


def test_validar_filtros_resumen_sin_argumentos_no_registra_errores():
    filtros, agrupar, errores = rs.validar_filtros_resumen({})
    assert filtros == {}
    assert agrupar == []
    assert errores == {}
