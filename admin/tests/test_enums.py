"""Tests de los enums del dominio del sistema."""

import enum

from src.core.models.enums import Condicion, EstadoPedido, TipoComida


def test_estado_pedido_define_los_tres_estados_del_circuito():
    assert [e.name for e in EstadoPedido] == ["confirmado", "autorizado", "rechazado"]


def test_estado_pedido_se_obtiene_a_partir_de_su_valor():
    assert EstadoPedido("autorizado") is EstadoPedido.autorizado


def test_tipo_comida_define_las_cuatro_comidas():
    assert [e.name for e in TipoComida] == ["desayuno", "almuerzo", "merienda", "cena"]


def test_tipo_comida_se_obtiene_a_partir_de_su_valor():
    assert TipoComida("merienda") is TipoComida.merienda


def test_condicion_define_regular_y_excepcion():
    assert Condicion.regular.value == "Regular"
    assert Condicion.excepcion.value == "Excepción"


def test_condicion_se_obtiene_a_partir_de_su_valor():
    assert Condicion("Excepción") is Condicion.excepcion


def test_los_enums_son_miembros_de_enum():
    for miembro in (*EstadoPedido, *TipoComida, *Condicion):
        assert isinstance(miembro, enum.Enum)


def test_los_valores_de_estado_pedido_coinciden_con_sus_nombres():
    for e in EstadoPedido:
        assert e.value == e.name
