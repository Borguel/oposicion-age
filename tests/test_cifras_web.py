"""Las cifras de preguntas oficiales de la web salen de frontend/assets/datos-preguntas.json (con fecha), no de números sueltos."""
import json
import os
import re

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(RAIZ, "frontend")


def _n(x):
    return f"{x:,}".replace(",", ".")


def _datos():
    with open(os.path.join(F, "assets", "datos-preguntas.json"), encoding="utf-8") as f:
        return json.load(f)


def _leer(*p):
    with open(os.path.join(F, *p), encoding="utf-8") as f:
        return f.read()


def test_los_datos_tienen_fecha_y_las_seis_oposiciones_publicas():
    d = _datos()
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", d["fecha"])
    assert set(d["oposiciones"]) == {"AGE", "GACE", "AUXILIAR", "GESTION_PROCESAL", "TRAMITACION_PROCESAL", "AUXILIO_JUDICIAL"}
    assert all(isinstance(v, int) and v > 0 for v in d["oposiciones"].values())


def test_la_home_muestra_el_total_y_el_desglose_del_fichero_de_datos():
    d = _datos()["oposiciones"]
    home = _leer("index.html")
    assert f">{_n(sum(d.values()))}<" in home
    for clave, etiqueta in (("AGE", "Administrativo"), ("GACE", "GACE"), ("AUXILIAR", "Auxiliar"), ("GESTION_PROCESAL", "Gestión Procesal"),
                            ("TRAMITACION_PROCESAL", "Tramitación Procesal"), ("AUXILIO_JUDICIAL", "Auxilio Judicial")):
        assert f"{etiqueta} {_n(d[clave])}" in home, clave


def test_las_guias_del_estado_citan_su_cifra():
    d = _datos()["oposiciones"]
    for carpeta, clave in (("oposicion-administrativo-estado-c1", "AGE"), ("oposicion-gace", "GACE"),
                           ("oposicion-auxiliar-administrativo-estado", "AUXILIAR")):
        t = _leer(carpeta, "index.html")
        assert f'data-preguntas-oficiales="{clave}"><strong>{_n(d[clave])} preguntas' in t, carpeta


def test_no_quedan_cifras_antiguas_ni_fuentes_de_la_competencia():
    home = _leer("index.html")
    assert "+1.655" not in home and "12.223" not in home
    for raiz, _, ficheros in os.walk(F):
        for nombre in ficheros:
            if nombre.endswith(".html"):
                assert "MPS Oposiciones" not in _leer(os.path.relpath(os.path.join(raiz, nombre), F)), os.path.join(raiz, nombre)
