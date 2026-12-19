"""Vigilancia de la web del Ministerio de Justicia: avisos «pendiente» por publicación nueva, sin publicar nada por sí sola."""
from datetime import datetime
from unittest.mock import MagicMock

import vigilancia_justicia_web as v

AHORA = datetime(2026, 12, 20, 11, 0)


def _tarjeta(fecha, titulo, docs=("A.pdf",)):
    enlaces = "".join(
        f'<li><a class="related-links__link" href="https://www.mjusticia.gob.es/documents/1/2/{d}/uuid?t=123">{d}</a></li>' for d in docs)
    return (f'<div class="empleo empleo__card"><p class="empleo__date">{fecha}</p>'
            f'<p class="empleo__title">{titulo}</p><ul>{enlaces}</ul></div>')


def _pagina(*tarjetas):
    return "<html><body>" + "".join(tarjetas) + "</body></html>"


def _respuesta(texto, error=None):
    r = MagicMock()
    r.text = texto
    r.raise_for_status = MagicMock(side_effect=error)
    return r


def _get_con(paginas, indices=None):
    """get() falso: las URL de PROCESOS devuelven `paginas[clave]`; los índices, `indices`."""
    por_url = {url: paginas.get(clave, _pagina()) for clave, (url, _o, _n) in v.PROCESOS.items()}
    por_url.update({url: (indices or {}).get(k, "<html></html>") for k, url in v.INDICES.items()})

    def get(url, **_kw):
        return _respuesta(por_url[url])
    return get


def _avisos(db):
    return [s.to_dict() for s in db.collection("avisos_oficiales").stream()]


def test_extrae_fecha_titulo_y_documentos_sin_datos_personales():
    entradas = v.extraer_entradas(_pagina(
        _tarjeta("18 de diciembre de 2026", "ACUERDO POR EL QUE SE PUBLICAN LAS RELACIONES DE APTOS Y NO APTOS", ("X.pdf", "Y.pdf")),
        _tarjeta("11 de diciembre de 2026", "Plantillas definitivas")))
    assert [e["fecha"] for e in entradas] == ["20261218", "20261211"]
    assert entradas[0]["titulo"].startswith("Acuerdo por el que se publican")  # mayúsculas -> frase
    assert len(entradas[0]["documentos"]) == 2 and "?t=" not in entradas[0]["documentos"][0][1]


def test_tipos_de_aviso():
    assert v.tipo_de_aviso("Acuerdo ... relaciones de aptos y no aptos") == "aprobados"
    assert v.tipo_de_aviso("Listado de admitidos y excluidos") == "lista_admitidos"
    assert v.tipo_de_aviso("Convocatoria examen incidencias") == "convocatoria"
    assert v.tipo_de_aviso("Sedes del examen") == "fecha_examen"
    assert v.tipo_de_aviso("Plantillas definitivas") == "otro"


def test_primera_vez_solo_avisa_de_lo_reciente_y_marca_lo_viejo_como_visto(db):
    pagina = _pagina(_tarjeta("18 de diciembre de 2026", "Acuerdo de aptos y no aptos"), _tarjeta("11 de octubre de 2026", "Antiguo"))
    creados = v.detectar_avisos_justicia_web(db, get=_get_con({"auxilio_libre_1549": pagina}), ahora=AHORA)
    assert creados == 1
    avisos = _avisos(db)
    assert len(avisos) == 1 and avisos[0]["estado"] == "pendiente" and avisos[0]["oposiciones"] == ["AUXILIO_JUDICIAL"]
    assert avisos[0]["tipo"] == "aprobados" and avisos[0]["fecha_boe"] == "20261218" and "mjusticia.gob.es" in avisos[0]["url_inap"]
    # segunda ejecución sin cambios: nada nuevo
    assert v.detectar_avisos_justicia_web(db, get=_get_con({"auxilio_libre_1549": pagina}), ahora=AHORA) == 0
    # aparece una publicación nueva: un aviso más (aunque la primera vez ya hubiese pasado)
    pagina2 = _pagina(_tarjeta("20 de diciembre de 2026", "Relación de aprobados"), _tarjeta("18 de diciembre de 2026", "Acuerdo de aptos y no aptos"))
    assert v.detectar_avisos_justicia_web(db, get=_get_con({"auxilio_libre_1549": pagina2}), ahora=AHORA) == 1


def test_un_fallo_de_red_no_corta_las_demas_paginas_ni_toca_el_estado_si_todo_falla(db):
    def get_roto(url, **_kw):
        raise ConnectionError("sin red")
    assert v.detectar_avisos_justicia_web(db, get=get_roto, ahora=AHORA) == 0
    assert "justicia_web_entradas_vistas" not in (db.collection("config").document("vigilancia_boe").get().to_dict() or {})


def test_pagina_de_proceso_nuevo_en_el_indice_avisa_solo_para_los_tres_cuerpos_y_tras_la_primera_vez(db):
    base = '<a href="/ciudadania/empleo-publico/acceso-libre/{}">x</a>'
    indice1 = base.format("auxilio-judicial-pjc15492025") + base.format("cuerpo-abogados-estado")
    v.detectar_avisos_justicia_web(db, get=_get_con({}, {"acceso-libre": indice1}), ahora=AHORA)
    assert _avisos(db) == []  # primera vez: línea base, sin avisos
    indice2 = indice1 + base.format("gesti%C3%B3n-pa-pjc2026") + base.format("cuerpo-nacional-medicos7")
    assert v.detectar_avisos_justicia_web(db, get=_get_con({}, {"acceso-libre": indice2}), ahora=AHORA) == 1
    aviso = _avisos(db)[0]
    assert aviso["oposiciones"] == ["GESTION_PROCESAL"] and aviso["tipo"] == "convocatoria" and aviso["estado"] == "pendiente"
