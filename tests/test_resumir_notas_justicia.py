"""El resumen de listas oficiales de Justicia solo devuelve agregados y lee bien las filas (incluidas notas negativas)."""
import json

import resumir_notas_justicia as r

APTOS = """
ÁMBITO: MADRID - SISTEMA GENERAL

DNI          APELLIDOS Y NOMBRE                          Aciertos        Errores        Omisiones    Nota

***0357**   PERSONA FICTICIA UNO, ANA                                   64             25           11          34,65
***7364**   PERSONA FICTICIA DOS, LUIS                                  59             20           21           32,4

ÁMBITO: MADRID - RESERVA DISCAPACITADOS

***1111**   PERSONA FICTICIA TRES, EVA                                  60             30           10           30
"""
NO_APTOS = """
Nº JUSTIFICANTE
790007465160000471   ASTURIAS                                 39             61            0          14,25
790007465160001625   ANDALUCIA                                19             81            0          -0,75
"""


def test_parsea_aptos_por_ambito_y_cupo():
    filas = r.parsear_aptos(APTOS)
    assert [(a, c, n) for a, c, _k, n in filas] == [("MADRID", "general", 34.65), ("MADRID", "general", 32.4), ("MADRID", "reserva", 30.0)]


def test_parsea_no_aptos_incluidas_notas_negativas():
    assert r.parsear_no_aptos(NO_APTOS) == [14.25, -0.75]


def test_nota_puesto_solo_con_suficientes_aptos():
    assert r.nota_puesto([60, 50, 40], 2) is None  # muy pocos aptos: no se publica
    assert r.nota_puesto([70, 60, 50, 40, 30, 20], 3) == 50
    assert r.nota_puesto([70, 60, 50, 40, 30, 20], 10) is None  # menos aptos que plazas


def test_el_resumen_no_contiene_nombres_ni_dni(tmp_path, monkeypatch):
    monkeypatch.setattr(r, "texto_pdf", lambda ruta: NO_APTOS if "NO_APTOS" in ruta else APTOS)
    for nombre in ("MADRID_EJERCICIO_1_X.pdf", "MADRID_EJERCICIO_2_X.pdf", "NO_APTOS_EJERCICIO_1_X.pdf"):
        (tmp_path / nombre).write_bytes(b"")
    salida = json.dumps(r.resumir(str(tmp_path), {"MADRID": [2, 1]}), ensure_ascii=False)
    assert "FICTICIA" not in salida and "***" not in salida and "7900" not in salida
    datos = json.loads(salida)
    assert datos["ej1"]["no_aptos"] == 2 and datos["ej1"]["aptos"] == 3
