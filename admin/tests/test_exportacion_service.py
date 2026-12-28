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


def test_validar_formato_rechaza_formato_desconocido():
    formato, errores = exp.validar_formato({"formato": "xml"})
    assert formato is None
    assert errores == {"formato": "Formato inválido. Valores permitidos: json, csv."}


def test_validar_formato_con_valor_vacio_rechaza():
    formato, errores = exp.validar_formato({"formato": ""})
    assert formato is None
    assert "formato" in errores


def test_validar_rango_obligatorio_sin_fechas_devuelve_dos_errores():
    errores = exp.validar_rango_obligatorio({})
    assert errores == {"fecha_desde": exp.MENSAJE_RANGO, "fecha_hasta": exp.MENSAJE_RANGO}


def test_validar_rango_obligatorio_con_fechas_no_devuelve_errores():
    args = {"fecha_desde": "2026-11-01", "fecha_hasta": "2026-11-17"}
    assert exp.validar_rango_obligatorio(args) == {}


def test_celda_segura_neutraliza_formulas_de_planilla():
    for valor in ("=SUMA(A1)", "+5", "-3", "@aviso", "\ttab", "\rret"):
        assert exp._celda_segura(valor) == "'" + valor


def test_celda_segura_deja_intactos_los_valores_seguros():
    assert exp._celda_segura("Cocina") == "Cocina"
    assert exp._celda_segura(42) == 42
    assert exp._celda_segura("total general") == "total general"


def test_a_csv_agrega_bom_utf8_y_saltos_crlf():
    texto = exp._a_csv(["A", "B"], [[1, "x"]])
    assert texto.startswith(exp.BOM_UTF8)
    assert texto.endswith("1,x\r\n")
    assert texto[1:] == "A,B\r\n1,x\r\n"


def test_csv_resumen_agrega_fila_de_total_general():
    resultado = {
        "agrupar_por": ["sector"],
        "data": [{"sector": "Cocina", "pedidas": 10, "autorizadas": 7, "diferencia": 3}],
        "total_general": {"pedidas": 10, "autorizadas": 7, "diferencia": 3},
    }
    texto = exp.csv_resumen(resultado, ("pedidas", "autorizadas", "diferencia"))
    lineas = texto[len(exp.BOM_UTF8):].split("\r\n")
    assert lineas[0] == "Sector,Pedidas,Autorizadas,Diferencia"
    assert lineas[1] == "Cocina,10,7,3"
    assert lineas[2] == "Total general,10,7,3"


def test_nombre_archivo_usa_el_rango_de_fechas():
    filtros = {"fecha_desde": "2026-11-01", "fecha_hasta": "2026-11-17"}
    nombre = exp.nombre_archivo("resumen_pedidos", filtros)
    assert nombre == "resumen_pedidos_2026-11-01_a_2026-11-17.csv"


def test_csv_comidas_autorizadas_arma_las_filas_por_persona():
    filas = [{
        "apellido": "Giménez", "nombre": "Joaquín", "dni": "40123456",
        "sector": "Cocina", "desayuno": 1, "almuerzo": 1, "merienda": 0, "cena": 0,
        "tipo_menu": "General",
    }]
    texto = exp.csv_comidas_autorizadas(filas)
    assert '"Giménez, Joaquín"' in texto
    assert "40123456" in texto
    assert texto.startswith(exp.BOM_UTF8 + "Apellido y nombre,DNI,Sector,Desayuno,Almuerzo,Merienda,Cena,Tipo de menú\r\n")
