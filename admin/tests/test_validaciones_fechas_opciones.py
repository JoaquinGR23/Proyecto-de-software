"""Tests de validacion de fechas ISO y de opciones permitidas."""

from datetime import date

from src.core.services.validaciones import validar_fecha_iso, validar_opcion


def test_validar_fecha_iso_valida_devuelve_una_fecha():
    errores = {}
    assert validar_fecha_iso(errores, "fecha", "2026-11-17") == date(2026, 11, 17)
    assert errores == {}


def test_validar_fecha_iso_acepta_espacios_en_los_bordes():
    errores = {}
    assert validar_fecha_iso(errores, "fecha", "  2026-11-17  ") == date(2026, 11, 17)
    assert errores == {}


def test_validar_fecha_iso_rechaza_formato_con_barras():
    errores = {}
    validar_fecha_iso(errores, "fecha", "17/11/2026")
    assert errores == {"fecha": "La fecha debe tener formato AAAA-MM-DD."}


def test_validar_fecha_iso_rechaza_fechas_que_no_existen():
    errores = {}
    validar_fecha_iso(errores, "fecha", "2026-02-30")
    assert errores == {"fecha": "La fecha debe tener formato AAAA-MM-DD."}


def test_validar_fecha_iso_obligatoria_vacia_registra_error():
    errores = {}
    validar_fecha_iso(errores, "fecha", None)
    assert errores == {"fecha": "La fecha es obligatoria."}


def test_validar_fecha_iso_opcional_vacia_no_registra_error():
    errores = {}
    assert validar_fecha_iso(errores, "fecha", "", obligatorio=False) is None
    assert errores == {}


def test_validar_fecha_iso_permite_etiquetas_personalizadas():
    errores = {}
    validar_fecha_iso(errores, "fecha_desde", "ayer", etiqueta="El parámetro fecha_desde")
    assert errores == {"fecha_desde": "El parámetro fecha_desde debe tener formato AAAA-MM-DD."}


def test_validar_opcion_acepta_un_valor_permitido():
    errores = {}
    valor = validar_opcion(errores, "estado", "autorizado",
                           {"confirmado", "autorizado"}, "El estado")
    assert valor == "autorizado"
    assert errores == {}


def test_validar_opcion_rechaza_un_valor_fuera_de_la_lista():
    errores = {}
    validar_opcion(errores, "estado", "pendiente", {"confirmado", "autorizado"}, "El estado")
    assert errores == {"estado": "El estado inválido: pendiente. Valores permitidos: autorizado, confirmado."}


def test_validar_opcion_opcional_vacia_no_registra_error():
    errores = {}
    assert validar_opcion(errores, "estado", "", {"confirmado"}, "El estado") is None
    assert errores == {}


def test_validar_opcion_obligatoria_vacia_registra_error():
    errores = {}
    validar_opcion(errores, "estado", None, {"confirmado"}, "El estado", obligatorio=True)
    assert errores == {"estado": "El estado es obligatorio."}


def test_validar_opcion_distingue_mayusculas_y_minusculas():
    errores = {}
    validar_opcion(errores, "estado", "Autorizado", {"autorizado"}, "El estado")
    assert "estado" in errores


def test_validar_opcion_en_lista_los_valores_permitidos_ordenados():
    errores = {}
    validar_opcion(errores, "estado", "x", {"b", "a"}, "El estado")
    assert errores["estado"] == "El estado inválido: x. Valores permitidos: a, b."


def test_validar_opcion_acepta_valores_con_tilde():
    errores = {}
    valor = validar_opcion(errores, "condicion", "Excepción",
                           {"Regular", "Excepción"}, "La condición")
    assert valor == "Excepción"
    assert errores == {}
