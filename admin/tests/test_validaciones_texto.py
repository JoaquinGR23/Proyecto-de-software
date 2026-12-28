"""Tests de validacion de textos, correos electronicos y DNI."""

import re

from src.core.services.validaciones import validar_dni, validar_email, validar_texto


def test_validar_texto_obligatorio_vacio_registra_error():
    errores = {}
    resultado = validar_texto(errores, "nombre", "   ", "El nombre")
    assert resultado is None
    assert errores == {"nombre": "El nombre es obligatorio."}


def test_validar_texto_con_etiqueta_femenina_concuerda_el_articulo():
    errores = {}
    validar_texto(errores, "descripcion", "", "La descripción")
    assert errores == {"descripcion": "La descripción es obligatoria."}


def test_validar_texto_opcional_vacio_no_registra_error():
    errores = {}
    resultado = validar_texto(errores, "alias", "", "El alias", obligatorio=False)
    assert resultado is None
    assert errores == {}


def test_validar_texto_limpia_los_espacios_y_devuelve_el_texto():
    errores = {}
    assert validar_texto(errores, "nombre", "  Cocina  ", "El nombre") == "Cocina"
    assert errores == {}


def test_validar_texto_rechaza_textos_mas_largos_que_el_maximo():
    errores = {}
    resultado = validar_texto(errores, "nombre", "x" * 21, "El nombre", maximo=20)
    assert resultado is None
    assert errores == {"nombre": "El nombre no puede superar los 20 caracteres."}


def test_validar_texto_acepta_textos_dentro_del_maximo():
    errores = {}
    assert validar_texto(errores, "nombre", "x" * 20, "El nombre", maximo=20) == "x" * 20
    assert errores == {}


def test_validar_texto_con_patron_valido_devuelve_el_texto():
    errores = {}
    patron = re.compile(r"^[A-Z0-9]+$")
    assert validar_texto(errores, "codigo", "ABC123", "El código", patron=patron) == "ABC123"
    assert errores == {}


def test_validar_texto_con_patron_invalido_registra_error_generico():
    errores = {}
    validar_texto(errores, "codigo", "abc!!", "El código",
                  patron=re.compile(r"^[A-Z0-9]+$"))
    assert errores == {"codigo": "El código no tiene un formato válido."}


def test_validar_texto_permite_personalizar_el_mensaje_de_patron():
    errores = {}
    validar_texto(errores, "codigo", "abc", "El código",
                  patron=re.compile(r"^[A-Z]+$"), msg_patron="Solo mayúsculas.")
    assert errores == {"codigo": "Solo mayúsculas."}


def test_validar_texto_no_pisa_un_error_ya_registrado():
    errores = {"nombre": "error previo"}
    validar_texto(errores, "nombre", "", "El nombre")
    assert errores["nombre"] == "error previo"


def test_validar_email_acepta_un_correo_valido():
    errores = {}
    correo = "juan.perez@hospital.gob.ar"
    assert validar_email(errores, "email", correo) == correo
    assert errores == {}


def test_validar_email_rechaza_un_correo_sin_arroba():
    errores = {}
    validar_email(errores, "email", "juan.hospital.gob.ar")
    assert errores == {"email": "El email no tiene un formato válido."}


def test_validar_email_rechaza_un_correo_sin_dominio():
    errores = {}
    validar_email(errores, "email", "juan@")
    assert errores == {"email": "El email no tiene un formato válido."}


def test_validar_email_obligatorio_vacio_registra_error():
    errores = {}
    validar_email(errores, "email", None)
    assert errores == {"email": "El email es obligatorio."}


def test_validar_email_acepta_hasta_cien_caracteres():
    email = "a" * 88 + "@ejemplo.com"
    assert len(email) == 100
    errores = {}
    assert validar_email(errores, "email", email) == email
    assert errores == {}


def test_validar_email_rechaza_mas_de_cien_caracteres():
    email = "a" * 89 + "@ejemplo.com"
    errores = {}
    validar_email(errores, "email", email)
    assert errores == {"email": "El email no puede superar los 100 caracteres."}


def test_validar_dni_acepta_ocho_digitos():
    errores = {}
    assert validar_dni(errores, "dni", "40123456") == "40123456"
    assert errores == {}


def test_validar_dni_acepta_siete_digitos():
    errores = {}
    assert validar_dni(errores, "dni", "4012345") == "4012345"
    assert errores == {}


def test_validar_dni_ignora_puntos_y_espacios():
    errores = {}
    assert validar_dni(errores, "dni", " 40.123.456 ") == "40123456"
    assert errores == {}


def test_validar_dni_rechaza_formatos_incompletos_o_con_letras():
    errores = {}
    validar_dni(errores, "dni", "401234")
    assert errores == {"dni": "El DNI debe tener 7 u 8 dígitos."}
    errores = {}
    validar_dni(errores, "dni", "40a12345")
    assert errores == {"dni": "El DNI debe tener 7 u 8 dígitos."}
