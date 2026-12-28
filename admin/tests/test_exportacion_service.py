"""Tests del servicio de exportacion a CSV: validaciones y armado de archivos."""

from src.core.services import exportacion_service as exp


def test_validar_formato_sin_parametro_devuelve_json():
    formato, errores = exp.validar_formato({})
    assert formato == "json"
    assert errores == {}
