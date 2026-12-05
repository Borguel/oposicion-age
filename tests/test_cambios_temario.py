"""Aplicar / descartar / revertir propuestas de cambio de temario
(cambios_temario.py), el endpoint del panel que lo usa y la aplicación
automática de la vigilancia del BOE para las leyes con "auto_aplicar"."""
from contextlib import contextmanager
from unittest.mock import patch

import cambios_temario
import vigilancia_boe
from oposiciones import coleccion_temario

_AUTH = {"Authorization": "Bearer x"}
_CHUNK = (coleccion_temario("GACE"), "bloque_05", "temas", "tema_07", "subbloques", "c1")
_TEXTO_ANTES = "El periodo de prueba no podrá exceder de seis meses."


@contextmanager
def _como_admin():
    with patch("auth_utils.firebase_auth.verify_id_token", return_value={"uid": "admin1", "email": "a@x.com", "admin": True}):
        yield


def _sembrar(db, estado="pendiente", **extra):
    db.sembrar(_CHUNK, {"titulo": "Estatuto de los Trabajadores", "texto": _TEXTO_ANTES})
    db.sembrar(("cambios_temario_propuestos", "p1"), {
        "oposicion": "GACE", "bloque_id": "bloque_05", "tema_id": "tema_07", "subbloque_id": "c1",
        "ley_nombre": "Estatuto de los Trabajadores", "boe_id": "BOE-A-2015-11430",
        "resumen": "Cambia el periodo de prueba.", "texto_eliminar": "seis meses", "texto_anadir": "un mes",
        "estado": estado, **extra,
    })


def _revisar(db, estado, **kw):
    return cambios_temario.revisar_propuesta(db, "p1", estado, revisor_uid="u1", revisor_email="u1@x.com", **kw)


# ------------------------------------------------------- revisar_propuesta


def test_aprobar_sustituye_el_texto_y_deja_constancia(db):
    _sembrar(db)

    r = _revisar(db, "aprobado")

    assert r["ok"] is True
    assert db.leer(_CHUNK)["texto"] == "El periodo de prueba no podrá exceder de un mes."
    p = db.leer(("cambios_temario_propuestos", "p1"))
    assert p["estado"] == "aprobado"
    assert p["revisado_por_email"] == "u1@x.com"
    assert "automatico" not in p


def test_aprobar_automaticamente_marca_la_propuesta_como_automatica(db):
    _sembrar(db)

    _revisar(db, "aprobado", automatico=True)

    assert db.leer(("cambios_temario_propuestos", "p1"))["automatico"] is True


def test_aprobar_si_el_texto_ya_no_coincide_no_toca_nada(db):
    _sembrar(db)
    db.sembrar(_CHUNK, {"titulo": "Estatuto de los Trabajadores", "texto": "Texto editado a mano."})

    r = _revisar(db, "aprobado")

    assert r["status"] == 409
    assert db.leer(_CHUNK)["texto"] == "Texto editado a mano."
    assert db.leer(("cambios_temario_propuestos", "p1"))["estado"] == "pendiente"


def test_una_propuesta_ya_revisada_no_se_vuelve_a_aplicar(db):
    _sembrar(db)
    _revisar(db, "aprobado")

    r = _revisar(db, "aprobado")

    assert r["status"] == 409
    assert db.leer(_CHUNK)["texto"] == "El periodo de prueba no podrá exceder de un mes."


def test_propuesta_inexistente_404(db):
    assert _revisar(db, "aprobado")["status"] == 404


def test_descartar_no_toca_el_texto(db):
    _sembrar(db)

    r = _revisar(db, "descartado")

    assert r["ok"] is True
    assert db.leer(_CHUNK)["texto"] == _TEXTO_ANTES
    assert db.leer(("cambios_temario_propuestos", "p1"))["estado"] == "descartado"


def test_revertir_restaura_el_texto_anterior(db):
    _sembrar(db)
    _revisar(db, "aprobado", automatico=True)

    r = _revisar(db, "revertido")

    assert r["ok"] is True
    assert db.leer(_CHUNK)["texto"] == _TEXTO_ANTES
    assert db.leer(("cambios_temario_propuestos", "p1"))["estado"] == "revertido"


def test_revertir_solo_vale_para_cambios_aprobados(db):
    _sembrar(db)  # pendiente

    r = _revisar(db, "revertido")

    assert r["status"] == 409
    assert db.leer(_CHUNK)["texto"] == _TEXTO_ANTES


def test_revertir_dos_veces_no_vuelve_a_tocar_el_texto(db):
    _sembrar(db)
    _revisar(db, "aprobado")
    _revisar(db, "revertido")

    r = _revisar(db, "revertido")

    assert r["status"] == 409
    assert db.leer(_CHUNK)["texto"] == _TEXTO_ANTES


def test_revertir_si_el_fragmento_se_edito_despues_pide_revision_manual(db):
    _sembrar(db)
    _revisar(db, "aprobado")
    db.sembrar(_CHUNK, {"titulo": "Estatuto de los Trabajadores", "texto": "Reescrito entero a mano."})

    r = _revisar(db, "revertido")

    assert r["status"] == 409
    assert db.leer(_CHUNK)["texto"] == "Reescrito entero a mano."
    assert db.leer(("cambios_temario_propuestos", "p1"))["estado"] == "aprobado"


# ----------------------------------------------------------- endpoint admin


def test_endpoint_aprobar_y_revertir(db, client):
    _sembrar(db)

    with _como_admin():
        aprobar = client.patch("/admin/api/cambios-temario/p1", json={"estado": "aprobado"}, headers=_AUTH)
        revertir = client.patch("/admin/api/cambios-temario/p1", json={"estado": "revertido"}, headers=_AUTH)

    assert aprobar.status_code == 200
    assert revertir.status_code == 200
    assert db.leer(_CHUNK)["texto"] == _TEXTO_ANTES
    assert db.leer(("cambios_temario_propuestos", "p1"))["estado"] == "revertido"


def test_endpoint_rechaza_un_estado_desconocido(db, client):
    _sembrar(db)
    with _como_admin():
        r = client.patch("/admin/api/cambios-temario/p1", json={"estado": "lo-que-sea"}, headers=_AUTH)
    assert r.status_code == 400


def test_el_listado_indica_si_lo_aplico_la_vigilancia(db, client):
    _sembrar(db, estado="aprobado", automatico=True)

    with _como_admin():
        d = client.get("/admin/api/cambios-temario?estado=aprobado", headers=_AUTH).get_json()

    assert d["cambios"][0]["automatico"] is True


# ------------------------------------------- aplicación automática (vigilancia)

_PROPUESTA = {
    "chunk_id_afectado": "c1", "resumen": "Cambia el periodo de prueba.",
    "texto_eliminar": "seis meses", "texto_anadir": "un mes",
}


def _ley(auto_aplicar):
    ley = {
        "nombre": "Estatuto de los Trabajadores (prueba)",
        "vigilar_desde": "2026-11-01",
        "bloque_tema": [("GACE", "bloque_05", "tema_07")],
    }
    if auto_aplicar:
        ley["auto_aplicar"] = True
    return ley


def _ejecutar_vigilancia(db, ley, propuesta=_PROPUESTA):
    from tests.test_vigilancia_boe import _get_con_bloques

    versiones = {"a14": ("2026-11-19", "Artículo 14 nuevo.")}
    with patch("vigilancia_boe.LEYES_VIGILADAS", {"BOE-A-2015-11430": ley}), \
         patch("vigilancia_boe.requests.get", side_effect=_get_con_bloques("2026-11-19", versiones, [])), \
         patch("generador_diff_temario.generar_propuesta_cambio", return_value=propuesta), \
         patch("vigilancia_boe.enviar_email_alerta_cambios_temario_aplicados") as mock_email, \
         patch("utils._limpiar_cache_temario") as mock_cache:
        creadas = vigilancia_boe.detectar_cambios_leyes_vigiladas(db)
    return creadas, mock_email, mock_cache


def _propuestas(db):
    return [doc.to_dict() for doc in db.collection("cambios_temario_propuestos").stream()]


def test_ley_con_auto_aplicar_aplica_el_cambio_y_avisa_por_correo(db):
    db.sembrar(_CHUNK, {"titulo": "Estatuto de los Trabajadores", "texto": _TEXTO_ANTES})

    creadas, mock_email, mock_cache = _ejecutar_vigilancia(db, _ley(auto_aplicar=True))

    assert creadas == 1
    assert db.leer(_CHUNK)["texto"] == "El periodo de prueba no podrá exceder de un mes."
    (p,) = _propuestas(db)
    assert p["estado"] == "aprobado"
    assert p["automatico"] is True
    mock_cache.assert_called_once()
    destinatario, cambios, resto = mock_email.call_args.args
    assert destinatario == "test@example.com"
    assert cambios[0]["texto_eliminar"] == "seis meses"
    assert cambios[0]["texto_anadir"] == "un mes"
    assert resto == []


def test_ley_sin_auto_aplicar_deja_la_propuesta_pendiente_y_la_lista_en_el_resumen(db):
    db.sembrar(_CHUNK, {"titulo": "Estatuto de los Trabajadores", "texto": _TEXTO_ANTES})

    creadas, mock_email, _ = _ejecutar_vigilancia(db, _ley(auto_aplicar=False))

    assert creadas == 1
    assert db.leer(_CHUNK)["texto"] == _TEXTO_ANTES
    assert _propuestas(db)[0]["estado"] == "pendiente"
    _, cambios, resto = mock_email.call_args.args
    assert cambios == []  # nada aplicado solo
    assert [r["resultado"] for r in resto] == ["pendiente"]
    assert resto[0]["articulo"] == "Artículo 14 nuevo."


def test_si_el_texto_no_se_puede_aplicar_sola_la_propuesta_queda_pendiente(db):
    # La propuesta (generada sobre el fragmento) ya no cuadra con el
    # texto guardado en el momento de aplicarla: nunca se fuerza.
    db.sembrar(_CHUNK, {"titulo": "Estatuto de los Trabajadores", "texto": _TEXTO_ANTES})
    with patch("cambios_temario.revisar_propuesta", return_value={"error": "no coincide", "status": 409}):
        creadas, mock_email, _ = _ejecutar_vigilancia(db, _ley(auto_aplicar=True))

    assert creadas == 1
    assert _propuestas(db)[0]["estado"] == "pendiente"
    assert db.leer(_CHUNK)["texto"] == _TEXTO_ANTES
    _, cambios, resto = mock_email.call_args.args
    assert cambios == [] and [r["resultado"] for r in resto] == ["pendiente"]


def test_solo_el_estatuto_y_la_ley_de_empleo_se_aplican_solos():
    # La Ley 1/2005 se quitó: casó su art. 47 con el de la Ley 42/2007 del temario.
    con_auto = {boe_id for boe_id, c in vigilancia_boe.LEYES_VIGILADAS.items() if c.get("auto_aplicar")}
    assert con_auto == {"BOE-A-2015-11430", "BOE-A-2023-5365"}


def test_una_propuesta_que_cambia_el_encabezado_del_articulo_no_se_aplica_sola(db):
    # Caso real: el art. 47 de la Ley 1/2005 (verificadores) casado con el
    # art. 47 de la Ley 42/2007 (Red Natura 2000) del temario.
    chunk_texto = "Artículo 47.  Coherencia y conectividad de la Red.\nCon el fin de mejorar la coherencia ecológica."
    db.sembrar(_CHUNK, {"titulo": "Biodiversidad", "texto": chunk_texto})
    propuesta = {
        "chunk_id_afectado": "c1", "resumen": "Cambia el artículo 47.",
        "texto_eliminar": chunk_texto,
        "texto_anadir": "Artículo 47.  Acreditación de los verificadores.\nLos verificadores deberán estar acreditados.",
        "requiere_revision": True,
    }
    creadas, mock_email, _ = _ejecutar_vigilancia(db, _ley(auto_aplicar=True), propuesta)

    assert creadas == 1
    assert db.leer(_CHUNK)["texto"] == chunk_texto
    (p,) = _propuestas(db)
    assert p["estado"] == "pendiente"
    assert p["requiere_revision"] is True
    _, cambios, resto = mock_email.call_args.args
    assert cambios == [] and [r["resultado"] for r in resto] == ["revisar"]


def test_un_articulo_que_cambia_en_la_ley_pero_no_esta_en_el_temario_no_genera_correo(db):
    # Es solo informativo (va contado en el informe semanal): no justifica un correo.
    db.sembrar(_CHUNK, {"titulo": "Estatuto de los Trabajadores", "texto": _TEXTO_ANTES})
    creadas, mock_email, _ = _ejecutar_vigilancia(db, _ley(auto_aplicar=True), propuesta=None)

    assert creadas == 0
    mock_email.assert_not_called()


def test_una_ficha_cuyo_titulo_no_es_de_la_ley_nunca_se_aplica_sola(db):
    # Caso real: el art. 47 de la Ley 1/2005 casado con el art. 47 (Red Natura
    # 2000) de la Ley 42/2007 del temario: aunque el encabezado coincida, el
    # título de la ficha delata que es otra norma.
    db.sembrar(_CHUNK, {"titulo": "Ley 42/2007, del Patrimonio Natural y de la Biodiversidad", "texto": _TEXTO_ANTES})
    creadas, mock_email, _ = _ejecutar_vigilancia(db, _ley(auto_aplicar=True))

    assert creadas == 1
    assert db.leer(_CHUNK)["texto"] == _TEXTO_ANTES  # no se tocó
    (p,) = _propuestas(db)
    assert p["estado"] == "pendiente" and p["requiere_revision"] is True
    assert "otra norma" in p["motivo_revision"]
    _, cambios, resto = mock_email.call_args.args
    assert cambios == [] and [r["resultado"] for r in resto] == ["revisar"]


def test_un_articulo_no_procesado_se_reintenta_al_dia_siguiente_y_no_se_da_la_ley_por_vista(db):
    from tests.test_vigilancia_boe import _get_con_bloques

    db.sembrar(_CHUNK, {"titulo": "Estatuto de los Trabajadores", "texto": _TEXTO_ANTES})
    versiones = {"a14": ("2026-11-19", "Artículo 14 nuevo."), "a15": ("2026-11-20", "Artículo 15 nuevo.")}
    llamadas = []

    def _generar(texto, subbloques, nombre=None, descartes=None):
        if texto.startswith("Artículo 14") and descartes is not None:
            descartes.append("no_procesado")  # la IA falló con el 14
            return None
        return _PROPUESTA

    ley = _ley(auto_aplicar=False)
    with patch("vigilancia_boe.LEYES_VIGILADAS", {"BOE-A-2015-11430": ley}), \
         patch("vigilancia_boe.requests.get", side_effect=_get_con_bloques("2026-11-20", versiones, llamadas)), \
         patch("generador_diff_temario.generar_propuesta_cambio", side_effect=_generar), \
         patch("vigilancia_boe.enviar_email_alerta_cambios_temario_aplicados"):
        vigilancia_boe.detectar_cambios_leyes_vigiladas(db)
        estado = db.leer(("config", "vigilancia_boe"))
        # Día 1: el 14 falló -> la ley NO se marca como vista y se anota el reintento.
        assert "BOE-A-2015-11430" not in (estado.get("leyes_fecha_vista") or {})
        assert estado["reintentos_no_procesado"]["BOE-A-2015-11430"] == {"n": 1, "bloques": ["a14"]}

        llamadas.clear()
        vigilancia_boe.detectar_cambios_leyes_vigiladas(db)
        # Día 2: solo se vuelve a pedir el artículo pendiente, no el 15.
        assert llamadas == ["a14"]


def test_tras_3_intentos_se_da_por_perdido_y_se_marca_la_ley_como_vista(db):
    from tests.test_vigilancia_boe import _get_con_bloques

    db.sembrar(_CHUNK, {"titulo": "Estatuto de los Trabajadores", "texto": _TEXTO_ANTES})
    db.sembrar(("config", "vigilancia_boe"),
               {"reintentos_no_procesado": {"BOE-A-2015-11430": {"n": 2, "bloques": ["a14"]}}})

    def _generar(texto, subbloques, nombre=None, descartes=None):
        descartes.append("no_procesado")
        return None

    with patch("vigilancia_boe.LEYES_VIGILADAS", {"BOE-A-2015-11430": _ley(auto_aplicar=False)}), \
         patch("vigilancia_boe.requests.get", side_effect=_get_con_bloques("2026-11-19", {"a14": ("2026-11-19", "Art 14")}, [])), \
         patch("generador_diff_temario.generar_propuesta_cambio", side_effect=_generar), \
         patch("vigilancia_boe.enviar_email_alerta_cambios_temario_aplicados"):
        vigilancia_boe.detectar_cambios_leyes_vigiladas(db)

    estado = db.leer(("config", "vigilancia_boe"))
    assert estado["leyes_fecha_vista"]["BOE-A-2015-11430"] == "2026-11-19"
    assert "BOE-A-2015-11430" not in estado["reintentos_no_procesado"]


def test_la_propuesta_guarda_el_contexto_para_preguntar_a_claude_y_el_listado_lo_devuelve(db, client):
    db.sembrar(_CHUNK, {"titulo": "Estatuto de los Trabajadores", "texto": _TEXTO_ANTES})
    _ejecutar_vigilancia(db, _ley(auto_aplicar=False))

    with _como_admin():
        d = client.get("/admin/api/cambios-temario?estado=pendiente", headers=_AUTH).get_json()

    (c,) = d["cambios"]
    assert c["articulo"] == "Artículo 14 nuevo."
    assert c["subbloque_titulo"] == "Estatuto de los Trabajadores"
    assert c["texto_vigente_boe"] == "Artículo 14 nuevo."


def test_aprobar_un_cambio_marca_a_revisar_las_preguntas_de_ese_articulo(db):
    from banco_preguntas_ia import guardar_pregunta_generada, preguntas_a_revisar

    db.sembrar(_CHUNK, {"titulo": "Estatuto de los Trabajadores", "texto": _TEXTO_ANTES})
    ficha = "bloque_05-tema_07-c1"
    fuente = lambda art: [{"norma": "ET", "articulo": art, "ficha": ficha}]  # noqa: E731
    base = {"opciones": {"A": "a", "B": "b", "C": "c", "D": "d"}, "respuesta_correcta": "A", "explicacion": "x",
            "tema_id": "bloque_05-tema_07", "tipo_pregunta": "memoria_literal"}
    guardar_pregunta_generada(db, "GACE", {**base, "pregunta": "¿Periodo de prueba?", "fuentes": fuente("Artículo 14")})
    guardar_pregunta_generada(db, "GACE", {**base, "pregunta": "¿Otro artículo?", "fuentes": fuente("Artículo 20")})
    db.sembrar(("cambios_temario_propuestos", "p9"), {
        "estado": "pendiente", "oposicion": "GACE", "bloque_id": "bloque_05", "tema_id": "tema_07", "subbloque_id": "c1",
        "ley_nombre": "Estatuto de los Trabajadores", "articulo": "Artículo 14. Duración.",
        "texto_eliminar": "seis meses", "texto_anadir": "un mes", "resumen": "r",
    })

    from cambios_temario import revisar_propuesta
    r = revisar_propuesta(db, "p9", "aprobado", revisor_uid="u", revisor_email="a@x.com")

    assert r.get("ok") is True
    marcadas = preguntas_a_revisar(db)
    assert [p["pregunta"] for p in marcadas] == ["¿Periodo de prueba?"]
    assert "Artículo 14" in marcadas[0]["motivo"]


# ------------------------------------------------ «Revisar a mano» (la IA falló)

def _vigilar_con_ia_que_falla(db, ley=None):
    def _no_procesa(texto, subbloques, nombre=None, descartes=None):
        if descartes is not None:
            descartes.append("no_procesado")
        return None

    from tests.test_vigilancia_boe import _get_con_bloques

    versiones = {"a14": ("2026-11-19", "Artículo 14. Texto nuevo.")}
    with patch("vigilancia_boe.LEYES_VIGILADAS", {"BOE-A-2015-11430": ley or _ley(auto_aplicar=True)}), \
         patch("vigilancia_boe.requests.get", side_effect=_get_con_bloques("2026-11-19", versiones, [])), \
         patch("generador_diff_temario.generar_propuesta_cambio", side_effect=_no_procesa), \
         patch("vigilancia_boe.enviar_email_alerta_cambios_temario_aplicados"):
        return vigilancia_boe.detectar_cambios_leyes_vigiladas(db)


def test_si_la_ia_falla_el_articulo_queda_visible_en_el_panel_como_revisar_a_mano(db):
    db.sembrar(_CHUNK, {"titulo": "Estatuto de los Trabajadores", "texto": _TEXTO_ANTES})

    _vigilar_con_ia_que_falla(db)

    (p,) = _propuestas(db)
    assert p["revisar_a_mano"] is True and p["estado"] == "pendiente" and p["requiere_revision"] is True
    assert p["texto_eliminar"] == "" and p["texto_anadir"] == ""
    assert "Texto nuevo" in p["texto_vigente_boe"] and p["articulo"].startswith("Artículo 14")
    assert p["fichas_candidatas"] == [{"chunk_id": "c1", "titulo": "Estatuto de los Trabajadores"}]


def test_los_reintentos_no_duplican_la_entrada_de_revisar_a_mano(db):
    db.sembrar(_CHUNK, {"titulo": "Estatuto de los Trabajadores", "texto": _TEXTO_ANTES})
    _vigilar_con_ia_que_falla(db)
    db.sembrar(("config", "vigilancia_boe"), {"leyes_fecha_vista": {}})  # el reintento vuelve a verla
    _vigilar_con_ia_que_falla(db)
    assert len(_propuestas(db)) == 1


def test_una_entrada_de_revisar_a_mano_no_se_puede_aprobar_ni_revertir(db):
    from cambios_temario import revisar_propuesta

    db.sembrar(("cambios_temario_propuestos", "r1"), {
        "estado": "pendiente", "revisar_a_mano": True, "oposicion": "GACE", "bloque_id": "bloque_05",
        "tema_id": "tema_07", "subbloque_id": "", "texto_eliminar": "", "texto_anadir": "",
    })
    r = revisar_propuesta(db, "r1", "aprobado", revisor_uid="u", revisor_email="a@x.com")
    assert r["status"] == 409 and "no lleva ningún cambio automático" in r["error"]
    assert db.leer(("cambios_temario_propuestos", "r1"))["estado"] == "pendiente"
    # «Ya lo he revisado» (descartar) sí se puede.
    assert revisar_propuesta(db, "r1", "descartado", revisor_uid="u", revisor_email="a@x.com").get("ok") is True


def test_si_un_reintento_si_funciona_la_entrada_de_revisar_a_mano_se_cierra_sola(db):
    db.sembrar(_CHUNK, {"titulo": "Estatuto de los Trabajadores", "texto": _TEXTO_ANTES})
    _vigilar_con_ia_que_falla(db)
    db.sembrar(("config", "vigilancia_boe"), {"leyes_fecha_vista": {}})

    creadas, _, _ = _ejecutar_vigilancia(db, _ley(auto_aplicar=False))

    assert creadas == 1
    estados = sorted((p.get("revisar_a_mano", False), p["estado"]) for p in _propuestas(db))
    assert estados == [(False, "pendiente"), (True, "descartado")]


def test_el_listado_del_panel_marca_las_entradas_de_revisar_a_mano(db, client):
    db.sembrar(("cambios_temario_propuestos", "r1"), {"estado": "pendiente", "revisar_a_mano": True, "motivo_revision": "x",
                                                      "fichas_candidatas": [{"chunk_id": "c1", "titulo": "T"}]})
    with _como_admin():
        d = client.get("/admin/api/cambios-temario", headers=_AUTH).get_json()
    assert d["cambios"][0]["revisar_a_mano"] is True and d["cambios"][0]["fichas_candidatas"][0]["chunk_id"] == "c1"
