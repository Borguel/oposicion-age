"""Exámenes oficiales de Justicia: ninguna pregunta ni opción arrastra texto que no es suya.

Caso real (15-12-2026): la pregunta 100 de Gestión JUS/1254/2022 (incidencias) llevaba, pegadas a la opción D, las cuatro
preguntas de reserva («RESERVA 1. …»); otros cuadernillos arrastraban cabeceras («MINISTERIO DE LA PRESIDENCIA…») o pies
(«Ejercicio 1 examen incidencias… Página 4 de 18») y dos reservas escaneadas, basura de OCR."""
import glob
import json
import os
import re

import pytest

import extraer_examenes_justicia as x

DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "datos_examenes", "justicia")
FICHEROS = sorted(glob.glob(os.path.join(DIR, "justicia_*.json")))

CONTAMINACION = re.compile(
    r"RESERVA\s*\d|P[áa]gina\s*\d+\s*de\s*\d+|MINISTERIO\s+DE\s+LA\s+PRESIDENCIA,\s*JUSTICIA\s+Y\s+RELACIONES|"
    r"EJERCICIO\s+PR[AÁ]CTICO|Ejercicio\s*\d+\s*examen|MINISTERIO\s+DE\s+JUSTICIA\s+MINISTERIO|\bCSV\b")


def _preguntas(d):
    out = list(d.get("preguntas") or [])
    for c in d.get("casos") or []:
        for v in c.values():
            if isinstance(v, list) and v and isinstance(v[0], dict) and "opciones" in v[0]:
                out += v
    return out


def test_hay_examenes_que_revisar():
    assert len(FICHEROS) >= 60


@pytest.mark.parametrize("ruta", FICHEROS, ids=[os.path.basename(f) for f in FICHEROS])
def test_ninguna_pregunta_arrastra_texto_ajeno(ruta):
    with open(ruta, encoding="utf-8") as f:
        d = json.load(f)
    problemas = []
    for p in _preguntas(d):
        assert sorted(p["opciones"]) == ["A", "B", "C", "D"], (ruta, p["numero"])
        textos = [("enunciado", p["pregunta"], 1000)] + [(f"opción {k}", v, 600) for k, v in p["opciones"].items()]
        for donde, t, maximo in textos:
            if not t or not t.strip():
                problemas.append((p["numero"], donde, "vacío"))
            elif CONTAMINACION.search(t) or len(t) > maximo:
                problemas.append((p["numero"], donde, t[:60]))
    assert not problemas, problemas


def test_las_reservas_de_gestion_1254_incidencias_ya_no_estan_pegadas():
    with open(os.path.join(DIR, "justicia_gestion_jus_1254_2022_incidencias_ej1.json"), encoding="utf-8") as f:
        d = json.load(f)
    por_num = {p["numero"]: p for p in d["preguntas"]}
    assert sorted(por_num) == list(range(1, 105))
    assert por_num[100]["opciones"]["D"] == (
        "En el plazo de tres días desde la celebración del acto del juicio publicándose y notificándose "
        "inmediatamente a las partes o sus representantes.")
    assert [por_num[n]["reserva"] for n in (101, 102, 103, 104)] == [True] * 4
    assert [por_num[n]["respuesta_correcta"] for n in (101, 102, 103, 104)] == ["B", "B", "C", "D"]


# ---- el extractor ----
def test_el_extractor_separa_las_reservas_numeradas_en_linea():
    texto = "\n".join([
        "100. Pregunta final:", "a) Uno.", "b) Dos.", "c) Tres.", "d) Cuatro.",
        "RESERVA 1. ¿Primera reserva?", "a) A.", "b) B.", "c) C.", "d) D.",
        "RESERVA 2. ¿Segunda reserva?", "a) A.", "b) B.", "c) C.", "d) D.",
    ])
    lineas = x._lineas_cuadernillo(texto)
    assert lineas.count("RESERVA.") == 2
    assert sum(1 for linea in lineas if linea.startswith(x._MARCA_RESERVA)) == 2


def test_el_extractor_quita_el_pie_de_pagina_de_incidencias():
    assert x._limpiar("Ejercicio 1 examen incidencias 19-11-2026 - Página 4 de 18") == ""


def test_el_extractor_quita_la_cabecera_del_ministerio_partida_en_varias_lineas():
    texto = "d) Última opción.\nMINISTERIO  \nDE LA PRESIDENCIA, JUSTICIA  \nY RELACIONES CON LAS CORTES\n101. Siguiente"
    assert "MINISTERIO" not in " ".join(x._lineas_cuadernillo(texto))
    # el nombre del Ministerio en el cuerpo de una pregunta (no en mayúsculas) se conserva
    cuerpo = "El Ministerio de la Presidencia, Justicia y Relaciones con las Cortes es competente."
    assert x._lineas_cuadernillo(cuerpo) == [cuerpo]


def test_el_validador_rechaza_una_opcion_contaminada():
    malo = {"preguntas": [{"numero": 1, "pregunta": "¿Q?", "opciones": {
        "A": "a", "B": "b", "C": "c", "D": "d. RESERVA 1. ¿Otra pregunta?"}}]}
    with pytest.raises(ValueError):
        x.validar_limpieza(malo)
    x.validar_limpieza({"preguntas": [{"numero": 1, "pregunta": "¿Q?", "opciones": {"A": "a", "B": "b", "C": "c", "D": "d"}}]})
