"""Tests de validacion de enteros y del numero de pagina."""

from src.core.services.validaciones import validar_entero, validar_pagina


def test_validar_entero_acepta_un_entero():
    errores = {}
    assert validar_entero(errores, "cantidad", 5, "La cantidad") == 5
    assert errores == {}


def test_validar_entero_acepta_un_texto_numerico():
    errores = {}
    assert validar_entero(errores, "cantidad", "12", "La cantidad") == 12
    assert errores == {}


def test_validar_entero_obligatorio_vacio_registra_error():
    errores = {}
    validar_entero(errores, "cantidad", "  ", "La cantidad")
    assert errores == {"cantidad": "La cantidad es obligatoria."}


def test_validar_entero_opcional_vacio_no_registra_error():
    errores = {}
    assert validar_entero(errores, "cantidad", None, "La cantidad", obligatorio=False) is None
    assert errores == {}


def test_validar_entero_rechaza_texto_no_numerico():
    errores = {}
    validar_entero(errores, "cantidad", "muchos", "La cantidad")
    assert errores == {"cantidad": "La cantidad debe ser un número entero."}


def test_validar_entero_rechaza_decimales():
    errores = {}
    validar_entero(errores, "cantidad", "3.5", "La cantidad")
    assert errores == {"cantidad": "La cantidad debe ser un número entero."}


def test_validar_entero_rechaza_valores_menores_que_el_minimo():
    errores = {}
    validar_entero(errores, "cantidad", 0, "La cantidad", minimo=1)
    assert errores == {"cantidad": "La cantidad debe ser mayor o igual a 1."}


def test_validar_entero_rechaza_valores_mayores_que_el_maximo():
    errores = {}
    validar_entero(errores, "cantidad", 101, "La cantidad", maximo=100)
    assert errores == {"cantidad": "La cantidad no puede ser mayor a 100."}


def test_validar_entero_acepta_valores_dentro_del_rango():
    errores = {}
    assert validar_entero(errores, "cantidad", 50, "La cantidad", minimo=1, maximo=100) == 50
    assert errores == {}


def test_validar_entero_acepta_el_valor_igual_al_minimo():
    errores = {}
    assert validar_entero(errores, "cantidad", 1, "La cantidad", minimo=1) == 1
    assert errores == {}


def test_validar_pagina_sin_valor_devuelve_uno():
    errores = {}
    assert validar_pagina(errores, None) == 1
    assert errores == {}


def test_validar_pagina_con_cadena_vacia_devuelve_uno():
    errores = {}
    assert validar_pagina(errores, "") == 1
    assert errores == {}


def test_validar_pagina_con_valor_valido_lo_devuelve():
    errores = {}
    assert validar_pagina(errores, "3") == 3
    assert errores == {}


def test_validar_pagina_con_cero_registra_error():
    errores = {}
    validar_pagina(errores, "0")
    assert errores == {"page": "El parámetro page debe ser mayor o igual a 1."}


def test_validar_pagina_negativa_registra_error():
    errores = {}
    validar_pagina(errores, "-2")
    assert errores == {"page": "El parámetro page debe ser mayor o igual a 1."}


def test_validar_pagina_no_numerica_registra_error():
    errores = {}
    validar_pagina(errores, "varias")
    assert errores == {"page": "El parámetro page debe ser un número entero."}
