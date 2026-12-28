"""Tests de las reglas de fechas de los pedidos: periodicidad y exclusiones."""

from datetime import date, time, timedelta

from src.core.services import pedido_service as ps


def test_fecha_fin_pedido_diaria_devuelve_el_mismo_dia():
    assert ps._fecha_fin_pedido(date(2026, 12, 28), "diaria") == date(2026, 12, 28)


def test_fecha_fin_pedido_semanal_cubre_siete_dias():
    fin = ps._fecha_fin_pedido(date(2026, 12, 28), "semanal")
    assert fin == date(2027, 1, 3)
    assert (fin - date(2026, 12, 28)).days == 6


def test_fecha_fin_pedido_mensual_usa_el_mismo_dia_del_mes_siguiente():
    assert ps._fecha_fin_pedido(date(2026, 1, 15), "mensual") == date(2026, 2, 14)
    assert ps._fecha_fin_pedido(date(2026, 1, 31), "mensual") == date(2026, 2, 27)


def test_fechas_excluidas_con_none_devuelve_conjunto_vacio():
    excluidas, mensaje = ps._fechas_excluidas(None, [date(2026, 12, 28)])
    assert excluidas == set()
    assert mensaje is None


def test_fechas_excluidas_rechaza_fechas_fuera_del_rango():
    rango = [date(2026, 12, 28), date(2026, 12, 29)]
    excluidas, mensaje = ps._fechas_excluidas(["2026-12-20"], rango)
    assert excluidas is None
    assert mensaje == "Hay fechas excluidas fuera del rango: 2026-12-20"


def test_armar_fechas_pedido_carga_diaria_de_un_dia_futuro(monkeypatch):
    monkeypatch.setattr(ps, "obtener_horario_corte", lambda: time(0, 0))
    futura = date.today() + timedelta(days=5)
    fechas, mensaje = ps.armar_fechas_pedido({"fecha": futura.isoformat()})
    assert mensaje is None
    assert fechas == [futura]
