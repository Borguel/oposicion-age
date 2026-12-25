"""Vigilancia de la web del Ministerio de Justicia: avisos «pendiente» por publicación nueva, sin publicar nada por sí sola."""
import re
from datetime import datetime
from unittest.mock import MagicMock

import vigilancia_justicia_web as v

AHORA = datetime(2026, 12, 20, 11, 0)


def _tarjeta(fecha, titulo, docs=None):
    if docs is None:  # un documento propio por publicación (si no, la deduplicación por documento las confundiría)
        docs = (re.sub(r"[^a-z0-9]+", "-", f"{fecha}-{titulo}".lower())[:60] + ".pdf",)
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
    # resultados parciales de un ejercicio: NO son «relación de aprobados» (aún no hay aprobados hasta el final del proceso)
    assert v.tipo_de_aviso("Acuerdo ... relaciones de aptos y no aptos") == "otro"
    assert v.tipo_de_aviso("Notas de los ejercicios 1 y 2") == "otro"
    assert v.tipo_de_aviso("Relación de personas aprobadas") == "aprobados"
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
    assert avisos[0]["tipo"] == "otro" and avisos[0]["fecha_boe"] == "20261218" and "mjusticia.gob.es" in avisos[0]["url_inap"]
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


def test_publicacion_colgada_en_la_pagina_de_otro_cuerpo_se_asigna_al_cuerpo_del_titulo(db):
    """22-12-2026: el Ministerio colgó las plantillas definitivas de Tramitación en la página de Auxilio Judicial."""
    assert v.oposiciones_del_titulo("Plantillas definitivas del proceso PJC/1549/2025, de Tramitación, examen de incidencias", ["AUXILIO_JUDICIAL"]) \
        == (["TRAMITACION_PROCESAL"], True)
    assert v.oposiciones_del_titulo("Acuerdo de aptos y no aptos", ["AUXILIO_JUDICIAL"]) == (["AUXILIO_JUDICIAL"], False)
    assert v.oposiciones_del_titulo("Listados de aspirantes Gestión 1549 Acceso Libre", ["GESTION_PROCESAL"]) == (["GESTION_PROCESAL"], False)
    pagina = _pagina(_tarjeta("22 de diciembre de 2026", "Plantillas definitivas del proceso PJC/1549/2025, de Tramitación, examen de incidencias"))
    assert v.detectar_avisos_justicia_web(db, get=_get_con({"auxilio_libre_1549": pagina}), ahora=AHORA) == 1
    aviso = _avisos(db)[0]
    assert aviso["oposiciones"] == ["TRAMITACION_PROCESAL"] and aviso["titulo"].startswith("Tramitación Procesal (acceso libre")
    assert "otro cuerpo" in aviso["resumen"]


def _aviso(db, titulo, fecha, estado="pendiente", ops=("AUXILIO_JUDICIAL",), url="https://www.mjusticia.gob.es/ciudadania/empleo-publico/acceso-libre/x", tipo="otro"):
    from datetime import datetime as _dt
    ref = db.collection("avisos_oficiales").document()
    ref.set({"titulo": titulo, "oposiciones": list(ops), "tipo": tipo, "fecha_boe": fecha, "estado": estado, "url_inap": url,
             "fecha_deteccion": _dt.utcnow().isoformat()})
    return ref.id


def _estado(db, aid):
    return db.collection("avisos_oficiales").document(aid).get().to_dict()


PROC = "Auxilio Judicial (acceso libre, Orden PJC/1549/2025)"


def test_la_plantilla_superada_por_las_notas_posteriores_se_descarta_sola_y_sin_publicar_nada(db):
    """Caso real (dic-2026): plantilla definitiva de incidencias de Auxilio (11-12) y notas de los ejercicios 1 y 2 (18-12)."""
    plantilla = _aviso(db, f"{PROC}: Acuerdo del TCU, plantillas definitivas del examen de incidencias", "20261211")
    notas = _aviso(db, f"{PROC}: Acuerdo por el que se publican las relaciones de aptos y no aptos", "20261218")
    descartados = v.descartar_avisos_superados(db, AHORA)
    assert len(descartados) == 1
    d = _estado(db, plantilla)
    assert d["estado"] == "descartado" and d["descartado_automaticamente"] is True and "20261218" in d["motivo_descarte"]
    assert d["revisado_por_email"] == "sistema (vigilancia)"
    assert _estado(db, notas)["estado"] == "pendiente"  # lo importante no se toca
    assert v.descartar_avisos_superados(db, AHORA) == []  # idempotente


def test_no_descarta_si_no_se_cumplen_todas_las_condiciones(db):
    plantilla = _aviso(db, f"{PROC}: Plantillas definitivas", "20261211")
    # notas ANTERIORES, de otro proceso, de otro cuerpo, descartadas, o que no son de la web del Ministerio: no superan nada
    _aviso(db, f"{PROC}: Notas de los ejercicios", "20261201")
    _aviso(db, "Tramitación Procesal (acceso libre, Orden PJC/1549/2025): Notas de los ejercicios", "20261218", ops=("TRAMITACION_PROCESAL",))
    _aviso(db, "Auxilio Judicial (promoción interna, otra orden): Notas de los ejercicios", "20261218")
    _aviso(db, f"{PROC}: Notas de los ejercicios (descartado a mano)", "20261218", estado="descartado")
    _aviso(db, f"{PROC}: Notas de los ejercicios", "20261218", url="https://www.inap.es/algo")
    assert v.descartar_avisos_superados(db, AHORA) == []
    assert _estado(db, plantilla)["estado"] == "pendiente"


def test_solo_se_descartan_plantillas_pendientes_nunca_otros_avisos_ni_publicados(db):
    otro = _aviso(db, f"{PROC}: Convocatoria del tercer ejercicio", "20261211")  # no es plantilla
    publicada = _aviso(db, f"{PROC}: Plantillas definitivas", "20261211", estado="publicado")
    _aviso(db, f"{PROC}: Notas de los ejercicios", "20261218")
    assert v.descartar_avisos_superados(db, AHORA) == []
    assert _estado(db, otro)["estado"] == "pendiente" and _estado(db, publicada)["estado"] == "publicado"


def test_publicado_tambien_supera_y_la_alerta_no_cuenta_los_avisos_que_nacen_descartados(db):
    plantilla_vieja = _aviso(db, f"{PROC}: Plantillas definitivas", "20261211")
    _aviso(db, f"{PROC}: Relaciones de aptos y no aptos", "20261218", estado="publicado")
    assert len(v.descartar_avisos_superados(db, AHORA)) == 1
    assert _estado(db, plantilla_vieja)["estado"] == "descartado"
    # la web trae la plantilla (11-12) y las notas (18-12) a la vez: se crean 2 avisos, pero solo las notas merecen alerta
    pagina = _pagina(_tarjeta("18 de diciembre de 2026", "Acuerdo de aptos y no aptos"), _tarjeta("11 de diciembre de 2026", "Plantillas definitivas del examen"))
    assert v.detectar_avisos_justicia_web(db, get=_get_con({"tramitacion_libre_1549": pagina}), ahora=AHORA) == 1
    tramitacion = [a for a in _avisos(db) if a["oposiciones"] == ["TRAMITACION_PROCESAL"]]
    assert sorted(a["estado"] for a in tramitacion) == ["descartado", "pendiente"]


def test_el_mismo_documento_en_la_pagina_de_otro_proceso_no_crea_un_segundo_aviso(db):
    """22/23-12-2026: las plantillas de Tramitación salen en la página de Auxilio y, al día siguiente, en la de Tramitación."""
    docs = ("PLANTILLAS+TR+1549.pdf", "ACUERDO+TR+1549.pdf")
    titulo = "Plantillas definitivas del proceso PJC/1549/2025, de Tramitación, examen de incidencias"
    en_auxilio = _pagina(_tarjeta("22 de diciembre de 2026", titulo, docs))
    assert v.detectar_avisos_justicia_web(db, get=_get_con({"auxilio_libre_1549": en_auxilio}), ahora=AHORA) == 1
    en_los_dos = {"auxilio_libre_1549": en_auxilio, "tramitacion_libre_1549": _pagina(_tarjeta("23 de diciembre de 2026", titulo, docs))}
    assert v.detectar_avisos_justicia_web(db, get=_get_con(en_los_dos), ahora=AHORA) == 0
    assert len(_avisos(db)) == 1 and _avisos(db)[0]["oposiciones"] == ["TRAMITACION_PROCESAL"]
    # y el siguiente ciclo, ya con la entrada marcada como vista, tampoco crea nada
    assert v.detectar_avisos_justicia_web(db, get=_get_con(en_los_dos), ahora=AHORA) == 0


def test_dos_entradas_con_los_mismos_documentos_en_una_misma_ejecucion_dan_un_aviso(db):
    docs = ("X.pdf", "Y.pdf")
    pagina_a = _pagina(_tarjeta("20 de diciembre de 2026", "Plantillas definitivas A", docs))
    pagina_b = _pagina(_tarjeta("20 de diciembre de 2026", "Plantillas definitivas B", docs))
    assert v.detectar_avisos_justicia_web(db, get=_get_con({"auxilio_libre_1549": pagina_a, "tramitacion_libre_1549": pagina_b}), ahora=AHORA) == 1


def test_documentos_distintos_o_sin_documentos_si_crean_aviso(db):
    pagina = _pagina(_tarjeta("20 de diciembre de 2026", "Notas del ejercicio 1", ("N1.pdf",)),
                     _tarjeta("20 de diciembre de 2026", "Notas del ejercicio 2", ("N2.pdf", "N3.pdf")),
                     _tarjeta("20 de diciembre de 2026", "Aviso sin documentos", ()))
    assert v.detectar_avisos_justicia_web(db, get=_get_con({"gestion_libre_1549": pagina}), ahora=AHORA) == 3


def test_la_primera_ejecucion_registra_los_documentos_de_lo_viejo_sin_avisar(db):
    vieja = _pagina(_tarjeta("11 de octubre de 2026", "Antiguo", ("VIEJO.pdf",)))
    assert v.detectar_avisos_justicia_web(db, get=_get_con({"auxilio_libre_1549": vieja}), ahora=AHORA) == 0
    estado = db.collection("config").document("vigilancia_boe").get().to_dict()
    assert estado["justicia_web_documentos_vistos"]  # quedó registrado
    # el mismo PDF en la página de otro proceso, ya como publicación nueva: no es nada nuevo
    otra = _pagina(_tarjeta("21 de diciembre de 2026", "Antiguo republicado", ("VIEJO.pdf",)))
    assert v.detectar_avisos_justicia_web(db, get=_get_con({"auxilio_libre_1549": vieja, "tramitacion_libre_1549": otra}), ahora=AHORA) == 0


def test_el_estado_de_documentos_vistos_tiene_un_tope(db):
    muchas = _pagina(*[_tarjeta("20 de diciembre de 2026", f"Publicación {i}", (f"D{i}.pdf",)) for i in range(5)])
    v.detectar_avisos_justicia_web(db, get=_get_con({"auxilio_libre_1549": muchas}), ahora=AHORA)
    assert len(db.collection("config").document("vigilancia_boe").get().to_dict()["justicia_web_documentos_vistos"]) == 5
