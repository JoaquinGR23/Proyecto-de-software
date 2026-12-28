"""Tests de validacion de textos, correos electronicos y DNI."""

import re

from src.core.services.validaciones import validar_dni, validar_email, validar_texto


def test_validar_texto_obligatorio_vacio_registra_error():
    errores = {}
    resultado = validar_texto(errores, "nombre", "   ", "El nombre")
    assert resultado is None
    assert errores == {"nombre": "El nombre es obligatorio."}
