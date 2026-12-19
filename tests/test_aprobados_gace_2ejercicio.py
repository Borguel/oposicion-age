"""Artículo de los aprobados del 2.º ejercicio de GACE 2025 (INAP, 16-12-2026) y aviso de incapacidad permanente.

Garantiza: cifras de las fuentes oficiales, ningún dato personal de aspirantes, ninguna afirmación de que los aprobados
"tienen plaza", enlaces oficiales exactos y enlaces entre el artículo y el aviso."""
import json
import os
import re

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUTA = "blog/aprobados-segundo-ejercicio-gace-2025"
URL = "https://www.dominatuopo.com/" + RUTA + "/"
ENLACES_OFICIALES = [
    "https://sede.inap.gob.es/sites/sede/files/public/2026-12/ResolucinsuperansegundoejercicioGACE-L_ZAXU629J9Q_154AB89SD658.pdf",
    "https://sede.inap.gob.es/sites/sede/files/public/2026-12/2-GACE-L-SUP_GEN_MM5YKDFRFI_154AB89SD658.pdf",
    "https://sede.inap.gob.es/sites/sede/files/public/2026-12/2-GACE-L-SUP_CRD_XVXNA9KZ48_154AB89SD658.pdf",
    "https://sede.inap.gob.es/sites/sede/files/public/2026-12/Puntuacionesminimas2EJ2025GACE-L_L0XS6EEE5A_154AB89SD658.pdf",
    "https://sede.inap.gob.es/es/procedimientos-y-servicios/seleccion/procesos-selectivos-de-cuerpos-y-escalas-generales/"
    "cuerpo-de-gestion-de-la-administracion-civil-del-estado-ingreso-libre-convocatoria-2025",
]


def _leer(*partes):
    with open(os.path.join(RAIZ, "frontend", *partes), encoding="utf-8") as f:
        return f.read()


def _articulo():
    return _leer(*RUTA.split("/"), "index.html")


def _texto(html):
    sin = re.sub(r"<script.*?</script>", " ", html, flags=re.S)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", sin))


def test_metadatos_y_datos_estructurados():
    html = _articulo()
    titulo = re.search(r"<title>(.*?)</title>", html).group(1)
    desc = re.search(r'name="description" content="(.*?)"', html).group(1)
    assert len(titulo) <= 60 and len(desc) <= 160
    assert f'<link rel="canonical" href="{URL}"' in html
    tipos = []
    for bloque in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
        datos = json.loads(bloque)
        tipos.append(datos["@type"])
        if datos["@type"] == "Article":
            assert datos["dateModified"] == "2026-12-16" and datos["datePublished"] == "2026-12-16"
    assert {"Article", "FAQPage", "BreadcrumbList"} <= set(tipos)


def test_cifras_oficiales_presentes():
    texto = _texto(_articulo())
    for cifra in ("1.177", "1.090", "87", "30,23", "17,50", "1.356", "1.255", "29 de diciembre de 2026", "un mes"):
        assert cifra in texto, cifra
    assert 'data-plazo-hasta="2026-12-29"' in _articulo()
    # la resolución no escribe 1.177: se dice expresamente que es un recuento
    assert "recuento" in texto


def test_no_hay_datos_personales_de_aspirantes():
    html = _articulo()
    assert not re.search(r"\*{2,}\d{3,4}\*{1,}", html), "patrón de DNI enmascarado"
    assert not re.search(r"\b\d{8}[A-Z]\b|\b[XYZ]\d{7}[A-Z]\b", html), "DNI/NIE"
    # los CSV con nombres no deben estar en el repositorio
    for _raiz, _dirs, ficheros in os.walk(os.path.join(RAIZ, "frontend")):
        for f in ficheros:
            assert not re.search(r"listado-.*\.(csv|pdf)$", f, re.I), f


def test_no_afirma_que_los_aprobados_tienen_plaza():
    texto = _texto(_articulo()).lower()
    for frase in ("tienen plaza", "tienes plaza", "han aprobado la oposición", "han conseguido plaza", "obtienen plaza"):
        assert frase not in texto, frase
    assert "no es la relación definitiva ni significa tener plaza" in texto


def test_enlaces_oficiales_exactos_y_se_abren_fuera():
    html = _articulo()
    for url in ENLACES_OFICIALES:
        assert f'href="{url}" target="_blank" rel="noopener"' in html, url


def test_en_sitemap_y_con_enlaces_entrantes():
    assert f"<loc>{URL}</loc>" in _leer("sitemap.xml")
    for pagina in (
        ("blog", "administracion-del-estado", "index.html"),
        ("blog", "nota-de-corte-gace-administrativo-2026", "index.html"),
        ("blog", "convocatoria-gace-oep-2026", "index.html"),
        ("oposicion-gace", "index.html"),
    ):
        assert f"/{RUTA}/" in _leer(*pagina), pagina


def test_aviso_incapacidad_permanente_enlazado_en_las_dos_guias():
    guia = _leer("blog", "como-inscribirse-oposicion-estado", "index.html")
    assert 'id="incapacidad-permanente"' in guia
    assert "incapacidad permanente" in _texto(guia)
    assert "13.2" in guia and "4.13 a)" in guia and "4.11" in guia
    assert "Según el INAP" in guia or "según el INAP" in guia
    assert f"/{RUTA}/" in guia  # aviso -> artículo
    gace = _leer("oposicion-gace", "index.html")
    assert "/blog/como-inscribirse-oposicion-estado/#incapacidad-permanente" in gace
    # artículo -> aviso
    assert "/blog/como-inscribirse-oposicion-estado/#incapacidad-permanente" in _articulo()


def test_nota_de_corte_ya_no_dice_que_el_segundo_ejercicio_esta_pendiente():
    texto = _texto(_leer("blog", "nota-de-corte-gace-administrativo-2026", "index.html")).lower()
    assert "todavía pendiente de nota" not in texto
    assert "pendiente de que se publique su resultado" not in texto
    assert "todavía pendiente de resultado" not in texto
    assert "pendiente de publicar" not in texto


def test_aviso_incapacidad_cita_nota_oficial_y_plazo_de_subsanacion():
    guia = _leer("blog", "como-inscribirse-oposicion-estado", "index.html")
    assert "NOTAINFORMATIVAINCAPACIDADPERMANENTE_WX5U8972T7_154AB89SD658.pdf" in guia
    assert 'href="https://www.inap.es/es/node/1037"' in guia
    assert "diez días hábiles" in guia and "base 5.2" in guia and "base 4.14" in guia
