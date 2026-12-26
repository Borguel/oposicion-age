"""Contador anónimo de pruebas sin registro y demo con todas las oposiciones públicas."""
import re
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from oposiciones import OPOSICIONES
from pruebas_visitantes import resumen_semana

FRONTEND = Path(__file__).parent.parent / "frontend"
PUBLICAS = {op for op, d in OPOSICIONES.items() if not d.get("oculta")}


def _dia(hace=0):
    return (datetime.utcnow() - timedelta(days=hace)).strftime("%Y-%m-%d")


def test_cuenta_y_no_guarda_nada_de_la_persona(client, db):
    for _ in range(2):
        r = client.post("/demo/contador", json={"origen": "demo", "paso": "empezada", "oposicion": "GACE", "email": "a@example.org"},
                        headers={"X-Forwarded-For": "203.0.113.9"})
        assert r.status_code == 204
    assert db.leer(("pruebas_visitantes", _dia())) == {"demo_empezada_GACE": 2}


@pytest.mark.parametrize("cuerpo", [
    {"origen": "demo", "paso": "empezada", "oposicion": "METRO"},
    {"origen": "demo", "paso": "empezada", "oposicion": "x.y"},
    {"origen": "demo", "paso": "empezada", "oposicion": ["AGE"]},
    {"origen": "otro", "paso": "empezada", "oposicion": "AGE"},
    {"origen": "demo", "paso": {}, "oposicion": "AGE"},
    ["demo"], None,
])
def test_rechaza_datos_inesperados(client, db, cuerpo):
    assert client.post("/demo/contador", json=cuerpo).status_code == 400
    assert db.leer(("pruebas_visitantes", _dia())) is None


def test_resumen_de_los_ultimos_siete_dias(db):
    db.sembrar(("pruebas_visitantes", _dia()), {"demo_empezada_AGE": 3, "demo_terminada_AGE": 2})
    db.sembrar(("pruebas_visitantes", _dia(6)), {"articulo_empezada_GACE": 5, "articulo_terminada_GACE": 1})
    db.sembrar(("pruebas_visitantes", _dia(9)), {"demo_empezada_AGE": 100})
    assert resumen_semana(db) == ("Pruebas sin registro (7 días): demo 3 empezadas y 2 terminadas; "
                                  "artículos de examen 5 empezadas y 1 terminadas (GACE 5, AGE 3).")


def test_la_demo_ofrece_todas_las_oposiciones_publicas_y_ninguna_privada():
    html = (FRONTEND / "demo" / "index.html").read_text(encoding="utf-8")
    selector = re.search(r'<select id="demo-oposicion".*?</select>', html, re.S).group(0)
    assert set(re.findall(r'value="(\w+)"', selector)) == PUBLICAS


def test_los_enlaces_a_la_demo_llevan_una_oposicion_publica():
    usadas = set()
    for p in FRONTEND.rglob("*.html"):
        for op in re.findall(r'href="/demo/\?oposicion=(\w+)"', p.read_text(encoding="utf-8")):
            assert op in PUBLICAS, f"{p}: {op}"
            usadas.add(op)
    assert usadas == PUBLICAS


def test_los_articulos_que_se_contestan_tienen_una_respuesta_correcta_por_pregunta():
    articulos = [p for p in (FRONTEND / "blog").rglob("index.html") if "data-examen-oposicion" in p.read_text(encoding="utf-8")]
    assert len(articulos) == 3
    for p in articulos:
        s = p.read_text(encoding="utf-8")
        assert "/assets/examen-interactivo.js" in s and s.count('id="preguntas"') == 1
        bloques = s.split('<div class="examen-pregunta">')[1:]
        assert len(bloques) == 15 and all(b.count("examen-opcion--correcta") == 1 for b in bloques)
