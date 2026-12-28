"""Tests de las conversiones basicas: limpiar_texto, a_entero, parsear_bool y paginacion."""

from src.core.services.validaciones import (
    a_entero,
    calcular_total_paginas,
    limpiar_texto,
    parsear_bool,
)


def test_limpiar_texto_con_none_devuelve_cadena_vacia():
    assert limpiar_texto(None) == ""


def test_limpiar_texto_quita_espacios_de_los_bordes():
    assert limpiar_texto("  hola  ") == "hola"


def test_limpiar_texto_conserva_espacios_internos():
    assert limpiar_texto("hola mundo") == "hola mundo"


def test_limpiar_texto_convierte_numeros_a_texto():
    assert limpiar_texto(42) == "42"


def test_a_entero_acepta_un_entero():
    assert a_entero(7) == 7


def test_a_entero_acepta_texto_numerico():
    assert a_entero("12") == 12


def test_a_entero_rechaza_texto_no_numerico():
    assert a_entero("abc") is None


def test_a_entero_rechaza_booleanos():
    assert a_entero(True) is None


def test_a_entero_rechaza_decimales():
    assert a_entero(3.5) is None


def test_a_entero_con_none_devuelve_none():
    assert a_entero(None) is None


def test_parsear_bool_acepta_booleanos_nativos():
    assert parsear_bool(True) is True
    assert parsear_bool(False) is False


def test_parsear_bool_interpreta_textos_verdaderos():
    for valor in ("true", "1", "si", "sí", "yes", "on"):
        assert parsear_bool(valor) is True


def test_parsear_bool_interpreta_textos_falsos():
    for valor in ("false", "0", "no", "off"):
        assert parsear_bool(valor) is False


def test_parsear_bool_interpreta_numeros():
    assert parsear_bool(0) is False
    assert parsear_bool(1) is True


def test_parsear_bool_con_none_devuelve_default():
    assert parsear_bool(None) is False
    assert parsear_bool(None, default=True) is True


def test_parsear_bool_con_texto_desconocido_devuelve_default():
    assert parsear_bool("quizas") is False
    assert parsear_bool("quizas", default=True) is True


def test_calcular_total_paginas_con_division_exacta():
    assert calcular_total_paginas(50, 25) == 2


def test_calcular_total_paginas_redondea_hacia_arriba():
    assert calcular_total_paginas(51, 25) == 3


def test_calcular_total_paginas_con_total_cero_devuelve_una_pagina():
    assert calcular_total_paginas(0, 25) == 1
