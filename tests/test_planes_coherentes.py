"""Coherencia Básico/Premium: la tarjeta, la tabla comparativa, los Términos, los mensajes de la web y el backend dicen lo mismo
(PDF propios y Tu Tutor son solo Premium)."""
import os
import re

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _leer(*partes):
    with open(os.path.join(RAIZ, *partes), encoding="utf-8") as f:
        return f.read()


def test_la_tarjeta_basico_marca_pdf_y_tutor_como_no_incluidos():
    html = _leer("frontend", "planes", "index.html")
    tarjeta = html[html.index('<div class="plan-nombre">Básico</div>'):html.index('<div class="plan-nombre">Premium</div>')]
    no_incluidos = re.findall(r'<li class="plan-feature-no">(.*?)</li>', tarjeta, re.S)
    assert any("PDF" in x for x in no_incluidos)
    assert any("Tu Tutor" in x for x in no_incluidos)
    # y ninguna de las incluidas los promete
    incluidas = " ".join(re.findall(r'<li>(.*?)</li>', tarjeta, re.S))
    assert "PDF" not in incluidas and "Tutor" not in incluidas


def test_la_tabla_comparativa_marca_pdf_y_tutor_con_cruz_en_basico():
    html = _leer("frontend", "planes", "index.html")
    html = html[html.index("<table"):]
    for fila in ("Herramientas sobre tus PDF", "Tu Tutor"):
        trozo = html[html.index(fila):]
        trozo = trozo[:trozo.index("</tr>")]
        assert 'planes-tabla-cross">✕' in trozo, fila


def test_los_terminos_dicen_que_pdf_y_tutor_son_premium():
    t = _leer("frontend", "terminos", "index.html")
    basico = re.search(r"<strong>Básico</strong>.*?</li>", t, re.S).group(0)
    premium = re.search(r"<strong>Premium</strong>.*?</li>", t, re.S).group(0)
    assert "PDF" not in basico and "Tu Tutor" not in basico
    assert "PDF" in premium and "Tu Tutor" in premium


def test_ningun_mensaje_de_la_web_dice_que_el_plan_basico_basta_para_las_herramientas_de_pdf():
    for carpeta in ("subida-pdf-chat-pdf",):
        assert "Básico o superior" not in _leer("frontend", carpeta, "script.js")
    # el backend exige premium en todas las rutas de PDF
    pdf_ia = _leer("blueprints", "pdf_ia.py")
    assert 'requiere_plan(db, "basico"' not in pdf_ia


def test_la_home_no_promete_pdf_ni_tutor_en_basico():
    home = _leer("frontend", "index.html")
    bloque = home[home.index('<div class="pricing-teaser-card">'):home.index('<div class="pricing-teaser-card destacado">')]
    assert "PDF" not in bloque and "Tutor" not in bloque


def test_los_precios_se_muestran_con_iva_incluido_en_planes_home_y_terminos():
    planes = _leer("frontend", "planes", "index.html")
    assert planes.count("/mes · IVA incluido") == 2
    assert "IVA incl." in planes[planes.index('id="tabla-precio-basico"'):planes.index('id="tabla-precio-basico"') + 80]
    assert "IVA incl." in planes[planes.index('id="tabla-precio-premium"'):planes.index('id="tabla-precio-premium"') + 80]
    assert _leer("frontend", "index.html").count("/mes · IVA incluido</span>") == 2
    assert _leer("frontend", "terminos", "index.html").count("IVA incluido") == 2
    # el descuento visual de /planes reescribe el precio: debe conservar la leyenda
    js = _leer("frontend", "planes", "script.js")
    assert js.count("IVA incl") == 2


def test_ver_planes_de_mi_cuenta_lleva_la_oposicion_de_su_tarjeta():
    js = _leer("frontend", "mi-cuenta", "script.js")
    assert 'href="/planes/"' not in js
    assert js.count('href="/planes/?oposicion=${op.id}"') == 2
    # «Contratar otra oposición» sí debe pedir elegirla
    assert "data-sin-oposicion" in _leer("frontend", "mi-cuenta", "index.html")
