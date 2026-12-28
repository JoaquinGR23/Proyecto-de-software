"""Tests de las reglas de fechas de los pedidos: periodicidad y exclusiones."""

from datetime import date, time, timedelta

from src.core.services import pedido_service as ps


def test_fecha_fin_pedido_diaria_devuelve_el_mismo_dia():
    assert ps._fecha_fin_pedido(date(2026, 12, 28), "diaria") == date(2026, 12, 28)


def test_fecha_fin_pedido_semanal_cubre_siete_dias():
    fin = ps._fecha_fin_pedido(date(2026, 12, 28), "semanal")
    assert fin == date(2027, 1, 3)
    assert (fin - date(2026, 12, 28)).days == 6
