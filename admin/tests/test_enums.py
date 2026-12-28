"""Tests de los enums del dominio del sistema."""

import enum

from src.core.models.enums import Condicion, EstadoPedido, TipoComida


def test_estado_pedido_define_los_tres_estados_del_circuito():
    assert [e.name for e in EstadoPedido] == ["confirmado", "autorizado", "rechazado"]


def test_estado_pedido_se_obtiene_a_partir_de_su_valor():
    assert EstadoPedido("autorizado") is EstadoPedido.autorizado
