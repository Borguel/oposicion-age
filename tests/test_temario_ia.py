"""Contenido de IA en el puesto de trabajo (convocatoria 2026, BOE-A-2026-24839)."""
import re
from pathlib import Path

import pytest

import cargar_temario_ia as carga
from contenido_ia_puesto_trabajo import FICHAS_AUX_AGE, TITULO_TEMA_AUX_AGE

RAIZ = Path(__file__).resolve().parent.parent
GUIAS = [
    "frontend/oposicion-auxiliar-administrativo-estado/index.html",
    "frontend/oposicion-administrativo-estado-c1/index.html",
]


def test_fichas_validas():
    carga.validar_fichas(FICHAS_AUX_AGE)
    assert [f["id"] for f in FICHAS_AUX_AGE] == ["sub_ia_001", "sub_ia_002", "sub_ia_003", "sub_ia_004"]


def test_fichas_no_pisan_las_existentes():
    # Las fichas existentes son sub_div_NNN: los ids nuevos nunca colisionan.
    assert all(not f["id"].startswith("sub_div_") for f in FICHAS_AUX_AGE)


def test_titulo_con_enunciado_oficial():
    assert "Asistentes de inteligencia artificial en el puesto de trabajo" in TITULO_TEMA_AUX_AGE
    assert "Uso responsable y riesgos" in TITULO_TEMA_AUX_AGE


@pytest.mark.parametrize("ruta", GUIAS)
def test_guias_con_enunciado_oficial(ruta):
    html = (RAIZ / ruta).read_text(encoding="utf-8")
    assert "Asistentes de inteligencia artificial en el puesto de trabajo. Uso responsable y riesgos." in html


def test_normas_citadas_son_las_correctas():
    texto = " ".join(f["texto"] for f in FICHAS_AUX_AGE)
    for esperado in ("2024/1689", "2026/1744", "2 de diciembre de 2027", "2 de agosto de 2028", "AESIA", "Real Decreto 729/2023", "Ley 22/2021", "art. 22 RGPD",
                     "art. 41 de la Ley 40/2015", "Ley 15/2022", "art. 23"):
        assert esperado in texto, esperado
    # Nada de normas que no podemos verificar: solo las anteriores con número de Ley/RD/Reglamento.
    citadas = set(re.findall(r"(?:Real Decreto|Ley Orgánica|Ley|Reglamento \(UE\)) (?:\(UE\) )?\d+(?:/\d+)?", texto))
    permitidas = {"Reglamento (UE) 2024/1689", "Reglamento (UE) 2026/1744", "Reglamento (UE) 2016/679", "Real Decreto 729/2023",
                  "Ley 22/2021", "Ley Orgánica 3/2018", "Ley 40/2015", "Ley 15/2022"}
    assert citadas <= permitidas, citadas - permitidas


def test_informe_sin_credenciales_no_falla():
    filas = carga.informe(None)
    assert {f["op"] for f in filas} == {"AUXILIAR", "AGE"}
    assert all(f["titulo_nuevo"] == TITULO_TEMA_AUX_AGE for f in filas)


def test_plazo_28_o_29_y_banners_hasta_29():
    for ruta in (RAIZ / "frontend").rglob("index.html"):
        html = ruta.read_text(encoding="utf-8")
        assert 'data-visible-hasta="2026-12-28"' not in html, ruta


def test_articulo_ia_cumple_lo_basico():
    slug = "inteligencia-artificial-temario-auxiliar-administrativo-gace-2026"
    html = (RAIZ / "frontend" / "blog" / slug / "index.html").read_text(encoding="utf-8")
    assert 'rel="canonical" href="https://www.dominatuopo.com/blog/' + slug + '/"' in html
    for ld in ('"@type": "Article"', '"@type": "FAQPage"', '"@type": "BreadcrumbList"'):
        assert ld in html
    assert "/assets/caducidad.js" in html and 'data-visible-hasta="2026-12-29"' in html
    assert "<script>" not in html  # CSP: sin scripts en línea
    assert slug in (RAIZ / "frontend" / "blog" / "administracion-del-estado" / "index.html").read_text(encoding="utf-8")
    assert slug in (RAIZ / "generar_sitemap.py").read_text(encoding="utf-8")


def test_fechas_del_reglamento_no_atribuyen_agosto_2027_al_alto_riesgo():
    texto = " ".join(f["texto"] for f in FICHAS_AUX_AGE)
    assert "han planteado aplazar" not in texto and "propuesta" not in texto.lower()
    html = (RAIZ / "frontend" / "blog" / "inteligencia-artificial-temario-auxiliar-administrativo-gace-2026" / "index.html").read_text(encoding="utf-8")
    assert "2026/1744" in html and "2-12-2027" in html and "2-8-2028" in html
    assert "28 o el 29" not in html


def test_articulo_ia_tiene_dieciseis_preguntas_con_respuesta():
    slug = "inteligencia-artificial-temario-auxiliar-administrativo-gace-2026"
    html = (RAIZ / "frontend" / "blog" / slug / "index.html").read_text(encoding="utf-8")
    assert html.count('class="examen-pregunta"') == 16
    assert html.count("Respuesta correcta:") == 16


def test_articulo_novedades_del_temario():
    slug = "novedades-temario-2026-auxiliar-administrativo-gace"
    html = (RAIZ / "frontend" / "blog" / slug / "index.html").read_text(encoding="utf-8")
    for ld in ('"@type": "Article"', '"@type": "FAQPage"', '"@type": "BreadcrumbList"'):
        assert ld in html
    assert "<script>" not in html and "/assets/caducidad.js" in html
    # Enlaces al BOE con la página exacta de cada programa de turno libre.
    for pagina in ("#page=26", "#page=36", "#page=56"):
        assert "BOE-A-2026-24839.pdf" + pagina in html
    assert "Pág. 161001" in html and "Pág. 161011" in html and "Pág. 161031" in html
    # Tabla de GACE con los 13 temas del bloque IV y el 12 nuevo.
    assert html.count("<td><strong>12</strong></td>") == 1
    assert slug in (RAIZ / "frontend" / "blog" / "administracion-del-estado" / "index.html").read_text(encoding="utf-8")
    assert slug in (RAIZ / "generar_sitemap.py").read_text(encoding="utf-8")
    ia = (RAIZ / "frontend" / "blog" / "inteligencia-artificial-temario-auxiliar-administrativo-gace-2026" / "index.html").read_text(encoding="utf-8")
    assert slug in ia


def test_auxiliar_tema_11_y_10_con_enunciado_oficial_en_la_guia_y_el_articulo():
    guia = (RAIZ / "frontend/oposicion-auxiliar-administrativo-estado/index.html").read_text(encoding="utf-8")
    assert "recurso contencioso-administrativo. Actividad administrativa impugnable" in guia
    assert "Funcionamiento electrónico del sector público" not in guia
    assert "Tribunal de Justicia de la Unión Europea." in guia
    art = (RAIZ / "frontend/blog/novedades-temario-2026-auxiliar-administrativo-gace/index.html").read_text(encoding="utf-8")
    assert "Auxiliar, bloque I, tema 11" in art and "no hemos encontrado temas nuevos ni eliminados" not in art
