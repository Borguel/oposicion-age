"""El formulario «Avísame de la convocatoria» debe cumplir RGPD/LSSI por
construcción: casilla de consentimiento sin marcar, información básica con
enlace a la política de privacidad y versión del texto sincronizada con el
backend (para saber qué aceptó cada persona)."""
import re
from pathlib import Path

import suscriptores_avisos as sa

FRONTEND = Path(__file__).resolve().parent.parent / "frontend"
JS = (FRONTEND / "assets" / "avisame.js").read_text(encoding="utf-8")


def test_la_version_del_texto_coincide_con_la_del_backend():
    version = re.search(r'VERSION_TEXTO = "([^"]+)"', JS).group(1)
    assert version == sa.VERSION_TEXTO_CONSENTIMIENTO


def test_la_casilla_de_consentimiento_va_sin_marcar_y_es_obligatoria():
    casilla = re.search(r'<input type="checkbox" name="consentimiento"[^>]*>', JS).group(0)
    assert "checked" not in casilla and "required" in casilla


def test_el_formulario_informa_de_responsable_finalidad_base_destinatarios_y_derechos():
    for clave in ("Responsable:", "Finalidad:", "Legitimación:", "Destinatarios:", "Derechos:", 'href="/privacidad/"'):
        assert clave in JS, clave
    assert "darme de baja" in JS.lower()


def test_las_oposiciones_del_formulario_coinciden_con_las_del_backend():
    claves = set(re.findall(r'\["([A-Z_]+)", "', JS))
    assert claves == set(sa.OPOSICIONES_AVISOS)


def test_solo_se_envia_el_correo_si_la_persona_acepta_y_no_se_precarga_ninguna_casilla_de_consentimiento():
    assert 'consentimiento: true' in JS and "form.elements.consentimiento.checked" in JS


def test_las_paginas_con_el_formulario_cargan_su_script_y_estilos():
    mal = []
    for p in FRONTEND.rglob("index.html"):
        t = p.read_text(encoding="utf-8")
        if "data-avisame" in t and ("/assets/avisame.js" not in t or "/assets/avisame.css" not in t):
            mal.append(p.relative_to(FRONTEND).as_posix())
    assert not mal, mal


def test_las_paginas_de_confirmar_y_baja_no_se_indexan_y_exigen_un_clic():
    for carpeta in ("confirmar", "baja"):
        t = (FRONTEND / "avisos-convocatoria" / carpeta / "index.html").read_text(encoding="utf-8")
        assert "noindex" in t and 'id="avisame-accion-boton"' in t
    assert "Disallow: /avisos-convocatoria/" in (FRONTEND / "robots.txt").read_text(encoding="utf-8")
    accion = (FRONTEND / "assets" / "avisame-accion.js").read_text(encoding="utf-8")
    assert 'addEventListener("click"' in accion  # no confirma ni da de baja solo por abrir el enlace


def test_el_panel_de_avisos_oficiales_tiene_el_boton_preguntar_a_claude_con_los_tres_veredictos():
    js = (FRONTEND / "admin" / "script.js").read_text(encoding="utf-8")
    assert "_textoParaClaudeAviso" in js and "data-preguntar-aviso" in js
    assert "PUBLICAR / DESCARTAR / EDITAR Y PUBLICAR" in js


def test_el_texto_para_claude_incluye_el_analisis_del_temario_y_la_pista_en_la_tarjeta():
    js = (FRONTEND / "admin" / "script.js").read_text(encoding="utf-8")
    for clave in ("temario-export", "TEMARIO: MODIFICAR / YA ESTÁ ACTUALIZADO / NO AFECTA", "NORMAS QUE ESTA DISPOSICIÓN MODIFICA",
                  "vigilancia-boe-estado", "Puede cambiar el temario"):
        assert clave in js, clave


def test_el_boton_principal_no_copia_el_texto_integro_y_hay_uno_secundario_que_si():
    js = (FRONTEND / "admin" / "script.js").read_text(encoding="utf-8")
    assert 'data-con-texto="1"' in js and "Copiar con el texto del BOE" in js
    assert "?texto=1" in js and "NO incluido a propósito" in js


def test_el_panel_distingue_las_entradas_de_revisar_a_mano():
    js = (FRONTEND / "admin" / "script.js").read_text(encoding="utf-8")
    for clave in ("revisar_a_mano", "_textoParaClaudeRevisarAMano", "Ya lo he revisado", "TEMARIO: MODIFICAR / YA ESTÁ ACTUALIZADO / NO ESTÁ EN EL TEMARIO"):
        assert clave in js, clave


def test_el_panel_avisa_de_las_fechas_no_confirmadas_y_de_los_avisos_por_busqueda_web():
    js = (FRONTEND / "admin" / "script.js").read_text(encoding="utf-8")
    for clave in ("fecha de publicación no confirmada", "NO CONFIRMADA", "más propensos a errores"):
        assert clave in js, clave
