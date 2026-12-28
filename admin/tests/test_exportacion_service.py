"""Tests del servicio de exportacion a CSV: validaciones y armado de archivos."""

from src.core.services import exportacion_service as exp


def test_validar_formato_sin_parametro_devuelve_json():
    formato, errores = exp.validar_formato({})
    assert formato == "json"
    assert errores == {}


def test_validar_formato_acepta_csv_con_mayusculas_y_espacios():
    formato, errores = exp.validar_formato({"formato": "  CSV "})
    assert formato == "csv"
    assert errores == {}
