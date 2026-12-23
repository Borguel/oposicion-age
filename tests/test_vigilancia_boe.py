"""Pruebas de vigilancia_boe.py: nunca publica/aplica nada sola -- solo
crea documentos "pendiente" en avisos_oficiales / cambios_temario_propuestos
para que el dueño los revise desde el panel de admin."""
from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch

import requests

import vigilancia_boe
from oposiciones import coleccion_temario


def _fecha_hace(dias):
    return (datetime.utcnow().date() - timedelta(days=dias)).strftime("%Y%m%d")


def _fake_response(dato_json):
    resp = MagicMock()
    resp.raise_for_status = MagicMock()
    resp.json = MagicMock(return_value=dato_json)
    return resp


def _sumario_con_item(identificador, titulo, url_html="https://www.boe.es/x"):
    # Estructura deliberadamente anidada de forma distinta a como se
    # "esperaría" -- _buscar_lista/_buscar_clave la deben encontrar solo
    # por el nombre de la clave, sin depender de una ruta fija exacta.
    return {
        "data": {"sumario": {"diario": [{"seccion": [{
            "item": [{"identificador": identificador, "titulo": titulo, "url_html": url_html}]
        }]}]}}
    }


def _respuesta_http_error(status_code):
    resp = MagicMock()
    resp.status_code = status_code
    error = requests.exceptions.HTTPError(response=resp)
    resp.raise_for_status = MagicMock(side_effect=error)
    return resp


class TestGetJsonReintentos:
    # _get_json antes fallaba directo ante cualquier error -- un 502/503/504
    # transitorio del BOE perdía el día entero. Ahora reintenta unas pocas
    # veces con backoff, solo para esos códigos.

    def test_reintenta_en_502_y_acaba_devolviendo_el_resultado_bueno(self):
        respuestas = [_respuesta_http_error(502), _respuesta_http_error(502), _fake_response({"ok": True})]
        with patch("vigilancia_boe.requests.get", side_effect=respuestas), \
             patch("vigilancia_boe.time.sleep") as mock_sleep:
            resultado = vigilancia_boe._get_json("https://www.boe.es/x")

        assert resultado == {"ok": True}
        assert mock_sleep.call_count == 2  # una espera antes de cada reintento

    def test_agota_los_reintentos_y_devuelve_none(self):
        respuestas = [_respuesta_http_error(503)] * vigilancia_boe._REINTENTOS_TRANSITORIOS_BOE
        with patch("vigilancia_boe.requests.get", side_effect=respuestas), \
             patch("vigilancia_boe.time.sleep"):
            resultado = vigilancia_boe._get_json("https://www.boe.es/x")

        assert resultado is None

    def test_un_404_no_se_reintenta(self):
        with patch("vigilancia_boe.requests.get", return_value=_respuesta_http_error(404)) as mock_get, \
             patch("vigilancia_boe.time.sleep") as mock_sleep:
            resultado = vigilancia_boe._get_json("https://www.boe.es/x")

        assert resultado is None
        mock_get.assert_called_once()  # sin reintentos para un error no transitorio
        mock_sleep.assert_not_called()


def test_detectar_avisos_oficiales_crea_aviso_pendiente(db):
    titulo = (
        "Resolución de la Subsecretaría por la que se aprueba la convocatoria del proceso selectivo para "
        "ingreso en el Cuerpo General Administrativo del Estado"
    )
    with patch("vigilancia_boe.requests.get", return_value=_fake_response(_sumario_con_item("BOE-A-2026-100", titulo))):
        creados = vigilancia_boe.detectar_avisos_oficiales(db)

    assert creados == 1
    avisos = list(db.collection("avisos_oficiales").stream())
    assert len(avisos) == 1
    d = avisos[0].to_dict()
    assert d["oposiciones"] == ["AGE"]
    assert d["tipo"] == "convocatoria"
    assert d["estado"] == "pendiente"
    assert d["titulo"] == titulo


def test_detectar_avisos_oficiales_una_resolucion_para_varios_cuerpos_crea_un_solo_aviso(db):
    # Menciona a la vez al Cuerpo General Administrativo (AGE) y al de
    # Gestión (GACE) -- debe quedar en UN solo aviso con las dos
    # oposiciones, no en dos avisos duplicados (uno por oposición).
    titulo = (
        "Resolución conjunta por la que se publica el llamamiento extraordinario del ejercicio único del "
        "Cuerpo General Administrativo del Estado y del Cuerpo de Gestión de la Administración Civil del Estado"
    )
    with patch("vigilancia_boe.requests.get", return_value=_fake_response(_sumario_con_item("BOE-A-2026-200", titulo))):
        creados = vigilancia_boe.detectar_avisos_oficiales(db)

    assert creados == 1
    avisos = list(db.collection("avisos_oficiales").stream())
    assert len(avisos) == 1
    assert avisos[0].to_dict()["oposiciones"] == ["AGE", "GACE"]


def test_detectar_avisos_oficiales_no_duplica_uno_ya_visto(db):
    titulo = "Convocatoria del Cuerpo General Administrativo del Estado"
    db.sembrar(("config", "vigilancia_boe"), {"avisos_ids_vistos": ["BOE-A-2026-100"]})
    with patch("vigilancia_boe.requests.get", return_value=_fake_response(_sumario_con_item("BOE-A-2026-100", titulo))):
        creados = vigilancia_boe.detectar_avisos_oficiales(db)

    assert creados == 0
    assert list(db.collection("avisos_oficiales").stream()) == []


def test_detectar_avisos_oficiales_ignora_mencion_sin_tipo_de_aviso_reconocible(db):
    # Menciona el cuerpo pero no ninguna palabra de convocatoria/lista/examen.
    titulo = "Nombramiento de un funcionario del Cuerpo General Administrativo del Estado"
    with patch("vigilancia_boe.requests.get", return_value=_fake_response(_sumario_con_item("BOE-A-2026-100", titulo))):
        creados = vigilancia_boe.detectar_avisos_oficiales(db)
    assert creados == 0


def test_clasificar_aviso_llamamiento_extraordinario_no_es_fecha_examen():
    # Un llamamiento extraordinario (repesca a un grupo reducido de
    # aspirantes) es distinto de la fecha del ejercicio de la convocatoria
    # oficial -- tipos separados a propósito, ver ETIQUETA_TIPO_AVISO.
    titulo = "Resolución por la que se publica el llamamiento extraordinario del ejercicio único"
    assert vigilancia_boe._clasificar_aviso(titulo) == "llamamiento_extraordinario"

    titulo_normal = "Resolución por la que se fija la fecha de examen del Cuerpo General Administrativo"
    assert vigilancia_boe._clasificar_aviso(titulo_normal) == "fecha_examen"


def test_detectar_avisos_oficiales_ignora_lo_irrelevante_para_las_3_oposiciones(db):
    titulo = "Convocatoria de becas de investigación para el Cuerpo de Ingenieros de Montes"
    with patch("vigilancia_boe.requests.get", return_value=_fake_response(_sumario_con_item("BOE-A-2026-100", titulo))):
        creados = vigilancia_boe.detectar_avisos_oficiales(db)
    assert creados == 0


def test_leyes_vigiladas_bloque_tema_bien_formado():
    # Guarda mínima contra erratas al ampliar LEYES_VIGILADAS a mano: cada
    # entrada debe apuntar a una de las 3 oposiciones reales, sin ids
    # repetidos dentro de la misma ley (repetir (oposicion, bloque, tema)
    # generaría la misma propuesta dos veces).
    oposiciones_validas = {"AGE", "GACE", "AUXILIAR", "GESTION_PROCESAL", "TRAMITACION_PROCESAL", "AUXILIO_JUDICIAL"}
    for boe_id, config_ley in vigilancia_boe.LEYES_VIGILADAS.items():
        assert config_ley["nombre"]
        vistos = set()
        for oposicion, bloque_id, tema_id in config_ley["bloque_tema"]:
            assert oposicion in oposiciones_validas, f"{boe_id}: oposición desconocida {oposicion!r}"
            assert bloque_id and tema_id, f"{boe_id}: bloque/tema vacío para {oposicion!r}"
            clave = (oposicion, bloque_id, tema_id)
            assert clave not in vistos, f"{boe_id}: entrada duplicada {clave!r}"
            vistos.add(clave)


def _metadatos(fecha):
    return {"data": {"metadatos": {"fecha_actualizacion": fecha}}}


def _indice(ids_bloque):
    return {"data": {"texto": {"bloque": [{"id": i} for i in ids_bloque]}}}


def _fake_bloque(fecha_publicacion, texto):
    # /texto/bloque solo sirve XML (con JSON da 400): una <version> por
    # redacción histórica, con el texto en párrafos.
    parrafos = "".join(f"<p class=\"parrafo\">{linea}</p>" for linea in texto.split("\n"))
    xml = (
        '<?xml version="1.0" encoding="utf-8"?><response><status><code>200</code></status><data>'
        f'<bloque id="a1"><version id_norma="BOE-A-1" fecha_publicacion="{fecha_publicacion}">{parrafos}</version></bloque>'
        "</data></response>"
    )
    resp = MagicMock()
    resp.raise_for_status = MagicMock()
    resp.content = xml.encode("utf-8")
    return resp


def test_detectar_cambios_leyes_vigiladas_crea_propuesta_pendiente(db):
    # Aislado del resto de LEYES_VIGILADAS reales (que van creciendo con el
    # tiempo) para que este test compruebe solo el filtrado de bloques de
    # artículo vs. disposición, sin acoplarse a cuántas leyes haya
    # configuradas en producción en cada momento.
    boe_id = "BOE-A-2015-11719"
    ley_trebep = vigilancia_boe.LEYES_VIGILADAS[boe_id]
    oposicion, bloque_id, tema_id = ley_trebep["bloque_tema"][0]
    db.sembrar(
        (coleccion_temario(oposicion), bloque_id, "temas", tema_id, "subbloques", "c1"),
        {"titulo": "TREBEP", "texto": "El plazo es de quince días hábiles."},
    )

    llamadas_bloque = []

    def _get(url, headers=None, timeout=None):
        if "metadatos" in url:
            return _fake_response(_metadatos("2026-01-15"))
        if "texto/indice" in url:
            # Mezcla real vista en producción: artículos + disposiciones
            # (transitoria/derogatoria/final) -- las disposiciones deben
            # descartarse ANTES de pedir su texto (la API del BOE devuelve
            # 400 para ellas, y el temario nunca las usa).
            return _fake_response(_indice(["a1", "dttercera", "ddunica", "dfprimera"]))
        if "texto/bloque" in url:
            llamadas_bloque.append(url)
            return _fake_bloque("2026-01-10", "El plazo es de veinte días hábiles.")
        raise AssertionError(f"URL inesperada: {url}")

    with patch("vigilancia_boe.LEYES_VIGILADAS", {boe_id: ley_trebep}), \
         patch("vigilancia_boe.requests.get", side_effect=_get), \
         patch("generador_diff_temario.generar_propuesta_cambio", return_value={
             "chunk_id_afectado": "c1",
             "resumen": "El plazo pasa de quince a veinte días hábiles.",
             "texto_eliminar": "quince días hábiles",
             "texto_anadir": "veinte días hábiles",
         }):
        creadas = vigilancia_boe.detectar_cambios_leyes_vigiladas(db)

    assert creadas == 1
    # Solo se pidió el texto del bloque de artículo -- las 3 disposiciones
    # ("dttercera", "ddunica", "dfprimera") se descartaron sin llamar a la API.
    assert llamadas_bloque == ["https://www.boe.es/datosabiertos/api/legislacion-consolidada/id/BOE-A-2015-11719/texto/bloque/a1"]
    propuestas = list(db.collection("cambios_temario_propuestos").stream())
    assert len(propuestas) == creadas
    d = propuestas[0].to_dict()
    assert d["estado"] == "pendiente"
    assert d["texto_eliminar"] == "quince días hábiles"
    assert d["texto_anadir"] == "veinte días hábiles"
    assert d["boe_id"] == boe_id

    # El estado (fecha_actualizacion vista) queda guardado para no
    # regenerar la misma propuesta en el siguiente ciclo.
    estado = db.leer(("config", "vigilancia_boe"))
    assert estado["leyes_fecha_vista"][boe_id] == "2026-01-15"


def test_detectar_cambios_leyes_vigiladas_no_hace_nada_si_la_ley_no_cambio(db):
    # Mismo aislamiento que el test anterior -- solo importa que, para UNA
    # ley cuya fecha ya está vista, no se pida más que /metadatos.
    boe_id = "BOE-A-2015-11719"
    ley_trebep = vigilancia_boe.LEYES_VIGILADAS[boe_id]
    db.sembrar(("config", "vigilancia_boe"), {"leyes_fecha_vista": {boe_id: "2026-01-15"}})

    with patch("vigilancia_boe.LEYES_VIGILADAS", {boe_id: ley_trebep}), \
         patch("vigilancia_boe.requests.get", return_value=_fake_response(_metadatos("2026-01-15"))) as mock_get, \
         patch("generador_diff_temario.generar_propuesta_cambio") as mock_generar:
        creadas = vigilancia_boe.detectar_cambios_leyes_vigiladas(db)

    assert creadas == 0
    mock_generar.assert_not_called()
    # Sin cambio de fecha, solo se llama a /metadatos (nunca se piden
    # índice/bloques de una ley que no ha cambiado).
    assert all("metadatos" in c.args[0] for c in mock_get.call_args_list)


def test_leyes_laborales_estan_vigiladas_con_vigilar_desde():
    # RD-ley 39/2026 (Estatuto de los Trabajadores, Ley 3/2023): ninguna
    # estaba en LEYES_VIGILADAS, así que la web no habría avisado sola.
    # "vigilar_desde" evita que la primera ejecución recorra todos los
    # artículos de cada ley. Los temas son los que de verdad contienen cada
    # norma según la copia del temario (el ET está en AGE bloque_04/tema_08 desde la reconstrucción del temario de Administrativo).
    nuevas = {
        "BOE-A-2015-11430": {("AGE", "bloque_04", "tema_08"), ("GACE", "bloque_05", "tema_07"), ("GACE", "bloque_05", "tema_08")},
        "BOE-A-2023-5365": {("GACE", "bloque_03", "tema_05")},
    }
    for boe_id, temas in nuevas.items():
        config = vigilancia_boe.LEYES_VIGILADAS[boe_id]
        assert set(config["bloque_tema"]) == temas
        assert config["vigilar_desde"] == "2026-11-01"


def test_leyes_vigiladas_no_tiene_ids_repetidos():
    # Un id repetido en el literal del diccionario pisa en silencio a la
    # entrada anterior (ya pasó: perdió "auto_aplicar" de la Ley 3/2023).
    import ast
    import inspect
    arbol = ast.parse(inspect.getsource(vigilancia_boe))
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Assign) and any(getattr(t, "id", "") == "LEYES_VIGILADAS" for t in nodo.targets):
            claves = [k.value for k in nodo.value.keys]
            repetidas = {c for c in claves if claves.count(c) > 1}
            assert not repetidas, repetidas
            return
    raise AssertionError("no se encontró LEYES_VIGILADAS")


def test_la_ley_3_2023_y_la_4_2023_no_se_confunden():
    # Error real (1-dic-2026): "Ley 3/2023, de Empleo" estaba con el id de la
    # Ley 4/2023 (LGTBI). Los ids salen de los códigos electrónicos del BOE.
    leyes = vigilancia_boe.LEYES_VIGILADAS
    assert "3/2023" in leyes["BOE-A-2023-5365"]["nombre"]
    assert "4/2023" in leyes["BOE-A-2023-5366"]["nombre"]
    assert not leyes["BOE-A-2023-5366"].get("auto_aplicar")


def test_la_ley_1_2005_ya_no_se_vigila_porque_no_esta_en_el_temario():
    assert "BOE-A-2005-3941" not in vigilancia_boe.LEYES_VIGILADAS


def test_las_leyes_ampliadas_no_se_aplican_solas_y_solo_miran_cambios_nuevos():
    con_auto = {"BOE-A-2015-11430", "BOE-A-2023-5365"}
    antiguas = {
        "BOE-A-2015-11719", "BOE-A-2015-10566", "BOE-A-2015-10565", "BOE-A-2017-12902", "BOE-A-2013-12887",
        "BOE-A-1981-10325", "BOE-A-1979-23709", "BOE-A-1997-25336", "BOE-A-1985-12666", "BOE-A-1985-5392",
        "BOE-A-2000-544", "BOE-A-2018-16673", "BOE-A-2007-6115", "BOE-A-2004-21760", "BOE-A-1954-15431",
        "BOE-A-2003-20254", "BOE-A-1998-16718", "BOE-A-2007-19814", "BOE-A-1985-151", "BOE-A-2000-12140",
        "BOE-A-2012-5730", "BOE-A-1982-11584",
    }
    for boe_id, config in vigilancia_boe.LEYES_VIGILADAS.items():
        if boe_id in antiguas | {"BOE-A-2015-11430", "BOE-A-2023-5365"}:
            continue
        assert boe_id not in con_auto
        assert not config.get("auto_aplicar"), boe_id
        # Las normas que solo alimentan Justicia se empezaron a vigilar con su salida a producción (14-12-2026).
        solo_justicia = all(o in {"GESTION_PROCESAL", "TRAMITACION_PROCESAL", "AUXILIO_JUDICIAL"} for o, _b, _t in config["bloque_tema"])
        assert config["vigilar_desde"] == ("2026-12-14" if solo_justicia else "2026-12-01"), boe_id
    # Algunas ampliaciones concretas, comprobadas contra el contenido real del temario.
    leyes = vigilancia_boe.LEYES_VIGILADAS
    assert ("AUXILIAR", "bloque_01", "tema_15") in leyes["BOE-A-2003-21614"]["bloque_tema"]  # Ley 47/2003
    assert ("GACE", "bloque_03", "tema_03") in leyes["BOE-A-2007-21490"]["bloque_tema"]  # Ley 42/2007
    assert ("GACE", "bloque_05", "tema_09") in leyes["BOE-A-2003-7527"]["bloque_tema"]  # RD 375/2003
    assert ("GACE", "bloque_05", "tema_09") in leyes["BOE-A-2000-12140"]["bloque_tema"]  # ahora GACE V.9 incluye el RDLeg 4/2000


def test_el_titulo_del_boe_debe_coincidir_con_la_entrada():
    f = vigilancia_boe.titulo_boe_coincide_con_entrada
    assert f("Ley 3/2023, de 28 de febrero, de Empleo", "Ley 3/2023, de Empleo") is True
    assert f("Ley 4/2023, de 28 de febrero, para la igualdad real y efectiva de las personas trans", "Ley 3/2023, de Empleo") is False
    assert f(None, "Ley 3/2023, de Empleo") is True  # sin título no se puede juzgar
    assert f("Ley de 16 de diciembre de 1954 sobre expropiación forzosa", "Ley de Expropiación Forzosa, de 16 de diciembre de 1954") is True
    assert f("Orden HAP/1949/2014, de 13 de octubre", "Orden HAP/1949/2014, Punto de Acceso General") is True


def test_una_entrada_con_el_id_equivocado_no_se_vigila_y_se_avisa(db):
    boe_id = "BOE-A-2023-5366"
    ley = {"nombre": "Ley 3/2023, de Empleo", "vigilar_desde": "2026-11-01", "bloque_tema": [("GACE", "bloque_03", "tema_05")]}
    llamadas = []

    def _get(url, headers=None, timeout=None):
        llamadas.append(url)
        if "metadatos" in url:
            return _fake_response({"data": {"metadatos": {
                "titulo": "Ley 4/2023, de 28 de febrero, para la igualdad real y efectiva de las personas trans",
                "fecha_actualizacion": "2026-11-20",
            }}})
        raise AssertionError(f"URL inesperada: {url}")

    vigilancia_boe.PROBLEMAS_EJECUCION.clear()
    with patch("vigilancia_boe.LEYES_VIGILADAS", {boe_id: ley}), \
         patch("vigilancia_boe.requests.get", side_effect=_get), \
         patch("generador_diff_temario.generar_propuesta_cambio") as mock_generar:
        creadas = vigilancia_boe.detectar_cambios_leyes_vigiladas(db)

    assert creadas == 0
    mock_generar.assert_not_called()
    assert all("metadatos" in u for u in llamadas)
    assert any("revisar LEYES_VIGILADAS" in p for p in vigilancia_boe.PROBLEMAS_EJECUCION)
    vigilancia_boe.PROBLEMAS_EJECUCION.clear()


def _ley_nueva_con_bloques(db, boe_id="BOE-A-2015-11430"):
    ley = {
        "nombre": "Estatuto de los Trabajadores (prueba)",
        "vigilar_desde": "2026-11-01",
        "bloque_tema": [("GACE", "bloque_05", "tema_07")],
    }
    db.sembrar(
        (coleccion_temario("GACE"), "bloque_05", "temas", "tema_07", "subbloques", "c1"),
        {"titulo": "Estatuto de los Trabajadores", "texto": "El periodo de prueba no podrá exceder de seis meses."},
    )
    return boe_id, ley


def _get_con_bloques(fecha_ley, versiones_por_bloque, llamadas):
    def _get(url, headers=None, timeout=None):
        if "metadatos" in url:
            return _fake_response(_metadatos(fecha_ley))
        if "texto/indice" in url:
            return _fake_response(_indice(list(versiones_por_bloque)))
        if "texto/bloque" in url:
            id_bloque = url.rsplit("/", 1)[1]
            llamadas.append(id_bloque)
            fecha_version, texto = versiones_por_bloque[id_bloque]
            return _fake_bloque(fecha_version, texto)
        raise AssertionError(f"URL inesperada: {url}")
    return _get


_PROPUESTA_PRUEBA = {
    "chunk_id_afectado": "c1", "resumen": "Cambia el periodo de prueba.",
    "texto_eliminar": "seis meses", "texto_anadir": "un mes",
}


def test_ley_nueva_con_vigilar_desde_solo_propone_los_articulos_cambiados_desde_esa_fecha(db):
    boe_id, ley = _ley_nueva_con_bloques(db)
    llamadas = []
    versiones = {"a14": ("2026-11-19", "Artículo 14 nuevo."), "a15": ("2015-10-24", "Artículo 15 antiguo.")}

    with patch("vigilancia_boe.LEYES_VIGILADAS", {boe_id: ley}), \
         patch("vigilancia_boe.requests.get", side_effect=_get_con_bloques("2026-11-19", versiones, llamadas)), \
         patch("generador_diff_temario.generar_propuesta_cambio", return_value=_PROPUESTA_PRUEBA) as mock_generar:
        creadas = vigilancia_boe.detectar_cambios_leyes_vigiladas(db)

    assert creadas == 1
    assert mock_generar.call_count == 1  # solo se llamó a la IA por el artículo cambiado
    assert mock_generar.call_args.args[0] == "Artículo 14 nuevo."
    assert db.leer(("config", "vigilancia_boe"))["leyes_fecha_vista"][boe_id] == "2026-11-19"


def test_ley_nueva_con_vigilar_desde_no_hace_nada_si_no_se_ha_tocado_desde_esa_fecha(db):
    boe_id, ley = _ley_nueva_con_bloques(db)
    llamadas = []

    with patch("vigilancia_boe.LEYES_VIGILADAS", {boe_id: ley}), \
         patch("vigilancia_boe.requests.get", side_effect=_get_con_bloques("2026-05-02", {"a1": ("2026-05-02", "x")}, llamadas)), \
         patch("generador_diff_temario.generar_propuesta_cambio") as mock_generar:
        creadas = vigilancia_boe.detectar_cambios_leyes_vigiladas(db)

    assert creadas == 0
    assert llamadas == []  # ni siquiera se pidió el texto de ningún bloque
    mock_generar.assert_not_called()
    # Queda anotada como vista: en el futuro solo cuenta lo que cambie después.
    assert db.leer(("config", "vigilancia_boe"))["leyes_fecha_vista"][boe_id] == "2026-05-02"


def test_vigilar_desde_acepta_fechas_del_boe_sin_guiones(db):
    # El formato de fecha de la API del BOE no está verificado: se compara
    # solo por dígitos, así que "20261119" funciona igual que "2026-11-19".
    boe_id, ley = _ley_nueva_con_bloques(db)
    llamadas = []
    versiones = {"a14": ("20261119", "Artículo 14 nuevo."), "a15": ("20151024", "Artículo 15 antiguo.")}

    with patch("vigilancia_boe.LEYES_VIGILADAS", {boe_id: ley}), \
         patch("vigilancia_boe.requests.get", side_effect=_get_con_bloques("20261119T101500Z", versiones, llamadas)), \
         patch("generador_diff_temario.generar_propuesta_cambio", return_value=_PROPUESTA_PRUEBA) as mock_generar:
        creadas = vigilancia_boe.detectar_cambios_leyes_vigiladas(db)

    assert creadas == 1
    assert mock_generar.call_args.args[0] == "Artículo 14 nuevo."


def test_con_fecha_vista_guardada_manda_esa_y_no_vigilar_desde(db):
    boe_id, ley = _ley_nueva_con_bloques(db)
    db.sembrar(("config", "vigilancia_boe"), {"leyes_fecha_vista": {boe_id: "2026-11-25"}})
    llamadas = []
    versiones = {"a14": ("2026-11-19", "Artículo 14."), "a21": ("2026-11-30", "Artículo 21 bis.")}

    with patch("vigilancia_boe.LEYES_VIGILADAS", {boe_id: ley}), \
         patch("vigilancia_boe.requests.get", side_effect=_get_con_bloques("2026-11-30", versiones, llamadas)), \
         patch("generador_diff_temario.generar_propuesta_cambio", return_value=_PROPUESTA_PRUEBA) as mock_generar:
        creadas = vigilancia_boe.detectar_cambios_leyes_vigiladas(db)

    # El artículo 14 (19-nov) es posterior a vigilar_desde (1-nov) pero ya
    # estaba visto (25-nov): solo cuenta el 21 bis (30-nov).
    assert creadas == 1
    assert mock_generar.call_args.args[0] == "Artículo 21 bis."


def test_el_prefiltro_del_sumario_deja_pasar_el_estatuto_de_los_trabajadores_y_los_derechos_de_emision(db):
    titulos = [
        "Real Decreto-ley 39/2026, de 17 de noviembre, por el que se modifica el texto refundido de la Ley del Estatuto de los Trabajadores",
        "Real Decreto-ley 41/2026, de 20 de noviembre, por el que se modifica la Ley 1/2005, que regula el régimen del comercio de derechos de emisión de gases de efecto invernadero",
        "Real Decreto 902/2020, de igualdad retributiva entre mujeres y hombres",
    ]
    for titulo in titulos:
        assert any(p in titulo.lower() for p in vigilancia_boe._PALABRAS_POSIBLE_RELEVANCIA_TEMARIO), titulo


def test_bloque_con_texto_solo_espacios_se_descarta(db):
    # or "" en _buscar_clave(...) solo protege contra ausencia/None -- un
    # texto que sea solo espacios/saltos de línea pasaría el filtro
    # "if not texto_nuevo" sin el .strip().
    boe_id = "BOE-A-2015-11719"
    ley_trebep = vigilancia_boe.LEYES_VIGILADAS[boe_id]
    oposicion, bloque_id, tema_id = ley_trebep["bloque_tema"][0]
    db.sembrar(
        (coleccion_temario(oposicion), bloque_id, "temas", tema_id, "subbloques", "c1"),
        {"titulo": "TREBEP", "texto": "El plazo es de quince días hábiles."},
    )

    def _get(url, headers=None, timeout=None):
        if "metadatos" in url:
            return _fake_response(_metadatos("2026-01-15"))
        if "texto/indice" in url:
            return _fake_response(_indice(["a1"]))
        if "texto/bloque" in url:
            return _fake_bloque("2026-01-10", "   \n   ")
        raise AssertionError(f"URL inesperada: {url}")

    with patch("vigilancia_boe.LEYES_VIGILADAS", {boe_id: ley_trebep}), \
         patch("vigilancia_boe.requests.get", side_effect=_get), \
         patch("generador_diff_temario.generar_propuesta_cambio") as mock_generar:
        creadas = vigilancia_boe.detectar_cambios_leyes_vigiladas(db)

    assert creadas == 0
    mock_generar.assert_not_called()


class TestExistePropuestaPendienteReciente:
    # Dedup de cambios_temario_propuestos: evita generar la misma
    # propuesta dos veces si el workflow se dispara dos veces seguidas
    # (p. ej. un reintento manual mientras la ejecución anterior sigue en
    # curso, antes de que leyes_fecha_vista se actualice al final).

    def test_true_si_ya_hay_una_pendiente_reciente(self, db):
        db.sembrar(("cambios_temario_propuestos", "p1"), {
            "boe_id": "BOE-A-X", "subbloque_id": "c1", "estado": "pendiente",
            "fecha_deteccion": datetime.utcnow().isoformat(),
        })
        assert vigilancia_boe._existe_propuesta_pendiente_reciente(db, "BOE-A-X", "c1") is True

    def test_false_si_no_hay_ninguna(self, db):
        assert vigilancia_boe._existe_propuesta_pendiente_reciente(db, "BOE-A-X", "c1") is False

    def test_false_si_la_unica_pendiente_es_de_otro_subbloque(self, db):
        db.sembrar(("cambios_temario_propuestos", "p1"), {
            "boe_id": "BOE-A-X", "subbloque_id": "c2", "estado": "pendiente",
            "fecha_deteccion": datetime.utcnow().isoformat(),
        })
        assert vigilancia_boe._existe_propuesta_pendiente_reciente(db, "BOE-A-X", "c1") is False

    def test_ignora_una_ya_antigua_fuera_de_la_ventana(self, db):
        db.sembrar(("cambios_temario_propuestos", "p1"), {
            "boe_id": "BOE-A-X", "subbloque_id": "c1", "estado": "pendiente",
            "fecha_deteccion": (datetime.utcnow() - timedelta(hours=72)).isoformat(),
        })
        assert vigilancia_boe._existe_propuesta_pendiente_reciente(db, "BOE-A-X", "c1") is False

    def test_ignora_una_ya_no_pendiente(self, db):
        db.sembrar(("cambios_temario_propuestos", "p1"), {
            "boe_id": "BOE-A-X", "subbloque_id": "c1", "estado": "aprobado",
            "fecha_deteccion": datetime.utcnow().isoformat(),
        })
        assert vigilancia_boe._existe_propuesta_pendiente_reciente(db, "BOE-A-X", "c1") is False

    def test_si_la_consulta_falla_no_rompe_y_asume_que_no_hay_duplicado(self):
        # Simula, por ejemplo, que el índice compuesto de Firestore
        # todavía no se ha creado en la consola -- nunca debe reventar el
        # ciclo completo de vigilancia por esto.
        db_roto = MagicMock()
        db_roto.collection.side_effect = Exception("The query requires an index")
        assert vigilancia_boe._existe_propuesta_pendiente_reciente(db_roto, "BOE-A-X", "c1") is False


def test_detectar_cambios_leyes_vigiladas_no_duplica_si_ya_hay_propuesta_pendiente_reciente(db):
    boe_id = "BOE-A-2015-11719"
    ley_trebep = vigilancia_boe.LEYES_VIGILADAS[boe_id]
    oposicion, bloque_id, tema_id = ley_trebep["bloque_tema"][0]
    db.sembrar(
        (coleccion_temario(oposicion), bloque_id, "temas", tema_id, "subbloques", "c1"),
        {"titulo": "TREBEP", "texto": "El plazo es de quince días hábiles."},
    )
    db.sembrar(("cambios_temario_propuestos", "ya_existe"), {
        "boe_id": boe_id, "subbloque_id": "c1", "estado": "pendiente",
        "fecha_deteccion": datetime.utcnow().isoformat(),
    })

    def _get(url, headers=None, timeout=None):
        if "metadatos" in url:
            return _fake_response(_metadatos("2026-01-15"))
        if "texto/indice" in url:
            return _fake_response(_indice(["a1"]))
        if "texto/bloque" in url:
            return _fake_bloque("2026-01-10", "El plazo es de veinte días hábiles.")
        raise AssertionError(f"URL inesperada: {url}")

    with patch("vigilancia_boe.LEYES_VIGILADAS", {boe_id: ley_trebep}), \
         patch("vigilancia_boe.requests.get", side_effect=_get), \
         patch("generador_diff_temario.generar_propuesta_cambio", return_value={
             "chunk_id_afectado": "c1",
             "resumen": "El plazo pasa de quince a veinte días hábiles.",
             "texto_eliminar": "quince días hábiles",
             "texto_anadir": "veinte días hábiles",
         }):
        creadas = vigilancia_boe.detectar_cambios_leyes_vigiladas(db)

    assert creadas == 0
    propuestas = list(db.collection("cambios_temario_propuestos").stream())
    assert len(propuestas) == 1  # solo la ya sembrada, no se duplicó


def test_verificar_bloque_temas_referenciados_sin_faltantes_si_todo_existe(db):
    ley = {
        "nombre": "Ley de prueba",
        "bloque_tema": [("AGE", "bloque_01", "tema_01")],
    }
    db.sembrar(
        (coleccion_temario("AGE"), "bloque_01", "temas", "tema_01", "subbloques", "c1"),
        {"titulo": "x", "texto": "algo de contenido"},
    )

    with patch("vigilancia_boe.LEYES_VIGILADAS", {"BOE-A-TEST": ley}):
        faltantes = vigilancia_boe.verificar_bloque_temas_referenciados(db)

    assert faltantes == []
    estado = db.leer(("config", "vigilancia_boe"))
    assert estado["temas_faltantes"] == []
    assert estado["temas_faltantes_fecha"]


def test_verificar_bloque_temas_referenciados_detecta_tema_inexistente(db):
    ley = {
        "nombre": "Ley de prueba",
        "bloque_tema": [
            ("AGE", "bloque_01", "tema_01"),
            ("GACE", "bloque_09", "tema_99"),  # no existe en el temario
        ],
    }
    db.sembrar(
        (coleccion_temario("AGE"), "bloque_01", "temas", "tema_01", "subbloques", "c1"),
        {"titulo": "x", "texto": "algo de contenido"},
    )

    with patch("vigilancia_boe.LEYES_VIGILADAS", {"BOE-A-TEST": ley}):
        faltantes = vigilancia_boe.verificar_bloque_temas_referenciados(db)

    assert faltantes == [{"oposicion": "GACE", "bloque_id": "bloque_09", "tema_id": "tema_99"}]
    estado = db.leer(("config", "vigilancia_boe"))
    assert estado["temas_faltantes"] == faltantes


def test_verificar_bloque_temas_referenciados_no_duplica_entre_leyes(db):
    # La misma (oposicion, bloque_id, tema_id) referenciada por 2 leyes
    # distintas solo debe contarse una vez en el resultado.
    leyes = {
        "BOE-A-UNO": {"nombre": "Ley uno", "bloque_tema": [("AGE", "bloque_09", "tema_99")]},
        "BOE-A-DOS": {"nombre": "Ley dos", "bloque_tema": [("AGE", "bloque_09", "tema_99")]},
    }
    with patch("vigilancia_boe.LEYES_VIGILADAS", leyes):
        faltantes = vigilancia_boe.verificar_bloque_temas_referenciados(db)

    assert faltantes == [{"oposicion": "AGE", "bloque_id": "bloque_09", "tema_id": "tema_99"}]


class TestFechasARevisar:
    # _fechas_a_revisar es lo que decide qué días de sumario del BOE se
    # miran en cada ejecución -- antes de esto, detectar_avisos_oficiales
    # solo miraba "hoy", y cualquier publicación de un día en que el cron
    # no corrió (el caso real: el workflow se activó el 23/07/2026, un día
    # DESPUÉS del RD 606/2026 del 22/07/2026) se perdía para siempre.

    def test_sin_estado_previo_hace_backfill_maximo(self):
        fechas = vigilancia_boe._fechas_a_revisar({})
        assert len(fechas) == vigilancia_boe._DIAS_MAX_BACKFILL
        assert fechas[-1] == datetime.utcnow().strftime("%Y%m%d")

    def test_con_ultima_fecha_revisada_ayer_solo_devuelve_hoy(self):
        estado = {"avisos_ultima_fecha_revisada": _fecha_hace(1)}
        assert vigilancia_boe._fechas_a_revisar(estado) == [datetime.utcnow().strftime("%Y%m%d")]

    def test_con_hueco_revisa_los_dias_intermedios_sin_pasarse(self):
        # 3 días sin revisar (hace 3, hace 2, hace 1) + hoy = 4 fechas.
        estado = {"avisos_ultima_fecha_revisada": _fecha_hace(4)}
        fechas = vigilancia_boe._fechas_a_revisar(estado)
        assert fechas == [_fecha_hace(3), _fecha_hace(2), _fecha_hace(1), _fecha_hace(0)]

    def test_ya_revisado_hoy_no_devuelve_lista_vacia(self):
        # Una segunda ejecución manual el mismo día no debe romper (ni dejar
        # de revisar hoy) aunque "última revisada" ya sea hoy.
        estado = {"avisos_ultima_fecha_revisada": _fecha_hace(0)}
        assert vigilancia_boe._fechas_a_revisar(estado) == [_fecha_hace(0)]

    def test_backfill_nunca_supera_el_maximo_aunque_el_hueco_sea_enorme(self):
        estado = {"avisos_ultima_fecha_revisada": _fecha_hace(100)}
        fechas = vigilancia_boe._fechas_a_revisar(estado)
        assert len(fechas) == vigilancia_boe._DIAS_MAX_BACKFILL


class TestDetectarAvisosOficialesBackfillYEstado:

    def test_revisa_los_dias_sin_revisar_desde_la_ultima_ejecucion(self, db):
        db.sembrar(("config", "vigilancia_boe"), {"avisos_ultima_fecha_revisada": _fecha_hace(2)})
        with patch("vigilancia_boe.obtener_sumario_dia", return_value=[]) as mock_sumario:
            vigilancia_boe.detectar_avisos_oficiales(db)

        fechas_llamadas = [c.args[0] for c in mock_sumario.call_args_list]
        assert fechas_llamadas == [_fecha_hace(1), _fecha_hace(0)]

    def test_actualiza_fecha_revisada_aunque_no_haya_avisos_nuevos(self, db):
        with patch("vigilancia_boe.obtener_sumario_dia", return_value=[]):
            creados = vigilancia_boe.detectar_avisos_oficiales(db)

        assert creados == 0
        estado = db.leer(("config", "vigilancia_boe"))
        assert estado["avisos_ultima_fecha_revisada"] == _fecha_hace(0)

    def test_no_repite_el_mismo_dia_en_la_siguiente_ejecucion(self, db):
        with patch("vigilancia_boe.obtener_sumario_dia", return_value=[]):
            vigilancia_boe.detectar_avisos_oficiales(db)  # 1ª ejecución: fija "ultima revisada" a hoy

        with patch("vigilancia_boe.obtener_sumario_dia", return_value=[]) as mock_sumario:
            vigilancia_boe.detectar_avisos_oficiales(db)  # 2ª ejecución, mismo día

        # La 2ª ejecución solo debe volver a mirar HOY, no repetir todo el
        # backfill máximo otra vez.
        assert mock_sumario.call_count == 1
        assert mock_sumario.call_args.args[0] == _fecha_hace(0)

    def test_dia_con_fallo_de_consulta_no_avanza_la_fecha_revisada_mas_alla_de_el(self, db):
        # obtener_sumario_dia devuelve None (no []) cuando la consulta falló
        # de verdad (tras agotar los reintentos de _get_json) -- si se
        # tratara como "sin items" se perdería ese día para siempre en vez
        # de reintentarse la próxima vez, el mismo problema que motivó el
        # backfill. hace_hace(2) y hace_hace(1) tienen sumario; "hoy" falla.
        db.sembrar(("config", "vigilancia_boe"), {"avisos_ultima_fecha_revisada": _fecha_hace(3)})
        titulo = "Convocatoria del Cuerpo General Administrativo del Estado"

        def _sumario(fecha):
            if fecha == _fecha_hace(0):
                return None
            return [{"identificador": f"BOE-A-{fecha}", "titulo": titulo, "url_html": "https://www.boe.es/x"}]

        with patch("vigilancia_boe.obtener_sumario_dia", side_effect=_sumario):
            creados = vigilancia_boe.detectar_avisos_oficiales(db)

        # Los avisos de los días que sí se pudieron consultar (hace 2 y
        # hace 1) se guardan igual.
        assert creados == 2
        estado = db.leer(("config", "vigilancia_boe"))
        assert estado["avisos_ultima_fecha_revisada"] == _fecha_hace(1)

    def test_fallo_de_consulta_en_el_primer_dia_no_toca_el_estado(self, db):
        with patch("vigilancia_boe.obtener_sumario_dia", return_value=None):
            creados = vigilancia_boe.detectar_avisos_oficiales(db)

        assert creados == 0
        assert db.leer(("config", "vigilancia_boe")) is None


class TestRelevanciaTemarioConIA:
    # Segunda vía de detección: títulos que NO nombran ningún cuerpo
    # literalmente pero sí un término genérico de Administración/empleo
    # público -- ver _PALABRAS_POSIBLE_RELEVANCIA_TEMARIO. Caso real que la
    # motivó: el RD 606/2026 (Estatuto de la Autoridad Independiente para
    # la Igualdad de Trato y la No Discriminación) modificó el temario de
    # las 3 oposiciones sin mencionar ningún cuerpo en su título.

    def _item(self, identificador, titulo):
        return {"identificador": identificador, "titulo": titulo, "url_html": "https://www.boe.es/x"}

    def test_titulo_sin_cuerpo_ni_termino_generico_no_llega_a_la_ia(self, db):
        item = self._item("BOE-A-2026-1", "Anuncio de licitación de obras de reforma de un edificio")
        with patch("vigilancia_boe.obtener_sumario_dia", return_value=[item]), \
             patch("vigilancia_boe.call_deepseek_api") as mock_ia:
            creados = vigilancia_boe.detectar_avisos_oficiales(db)

        assert creados == 0
        mock_ia.assert_not_called()

    def test_titulo_con_termino_generico_y_la_ia_lo_marca_relevante_crea_aviso(self, db):
        titulo = (
            "Real Decreto 606/2026, de 22 de julio, por el que se aprueba el Estatuto de la Autoridad "
            "Independiente para la Igualdad de Trato y la No Discriminación, A.A.I."
        )
        item = self._item("BOE-A-2026-606", titulo)
        respuesta_ia = (
            '{"resultados": [{"indice": 0, "relevante": true, "oposiciones": ["AGE", "GACE"], '
            '"motivo": "Modifica el régimen de un organismo estudiado en el temario"}]}'
        )
        with patch("vigilancia_boe.obtener_sumario_dia", return_value=[item]), \
             patch("vigilancia_boe.call_deepseek_api", return_value=respuesta_ia) as mock_ia:
            creados = vigilancia_boe.detectar_avisos_oficiales(db)

        assert creados == 1
        mock_ia.assert_called_once()  # una sola llamada para todo el lote del día, no una por título
        avisos = list(db.collection("avisos_oficiales").stream())
        assert len(avisos) == 1
        d = avisos[0].to_dict()
        assert d["tipo"] == "posible_relevancia_temario"
        assert d["oposiciones"] == ["AGE", "GACE"]
        assert d["estado"] == "pendiente"
        assert "Modifica el régimen" in d["resumen"]

    def test_titulo_con_termino_generico_y_la_ia_lo_descarta_no_crea_aviso(self, db):
        titulo = "Resolución sobre subvenciones al sector público en materia de innovación"
        item = self._item("BOE-A-2026-700", titulo)
        respuesta_ia = '{"resultados": [{"indice": 0, "relevante": false}]}'
        with patch("vigilancia_boe.obtener_sumario_dia", return_value=[item]), \
             patch("vigilancia_boe.call_deepseek_api", return_value=respuesta_ia):
            creados = vigilancia_boe.detectar_avisos_oficiales(db)

        assert creados == 0
        assert list(db.collection("avisos_oficiales").stream()) == []

    def test_varios_candidatos_en_un_solo_dia_se_agrupan_en_una_unica_llamada(self, db):
        items = [
            self._item("BOE-A-2026-1", "Real Decreto sobre el Estatuto Básico del empleado público autonómico"),
            self._item("BOE-A-2026-2", "Orden por la que se regula la función pública sanitaria"),
        ]
        respuesta_ia = '{"resultados": []}'
        with patch("vigilancia_boe.obtener_sumario_dia", return_value=items), \
             patch("vigilancia_boe.call_deepseek_api", return_value=respuesta_ia) as mock_ia:
            vigilancia_boe.detectar_avisos_oficiales(db)

        assert mock_ia.call_count == 1
        # Los 2 títulos candidatos deben ir en el mismo prompt de la única llamada.
        mensajes = mock_ia.call_args.kwargs["messages"]
        contenido_user = mensajes[1]["content"]
        assert "Estatuto Básico del empleado público autonómico" in contenido_user
        assert "función pública sanitaria" in contenido_user

    def test_ia_sin_respuesta_no_rompe_el_ciclo(self, db):
        item = self._item("BOE-A-2026-1", "Real Decreto sobre el Estatuto Básico del empleado público")
        with patch("vigilancia_boe.obtener_sumario_dia", return_value=[item]), \
             patch("vigilancia_boe.call_deepseek_api", return_value=None):
            creados = vigilancia_boe.detectar_avisos_oficiales(db)

        assert creados == 0
        assert list(db.collection("avisos_oficiales").stream()) == []

    def test_titulo_con_cuerpo_literal_no_pasa_por_la_ia(self, db):
        # Si ya lo detecta la vía barata (nombre del cuerpo en el título),
        # no hace falta gastar una llamada a la IA para ese título.
        titulo = "Convocatoria del Cuerpo General Administrativo del Estado"
        item = self._item("BOE-A-2026-1", titulo)
        with patch("vigilancia_boe.obtener_sumario_dia", return_value=[item]), \
             patch("vigilancia_boe.call_deepseek_api") as mock_ia:
            creados = vigilancia_boe.detectar_avisos_oficiales(db)

        assert creados == 1
        mock_ia.assert_not_called()

    def test_mas_de_30_candidatos_se_trunca_para_controlar_el_coste(self, db):
        items = [
            self._item(f"BOE-A-2026-{i}", f"Real Decreto {i} sobre el Estatuto Básico del empleado público")
            for i in range(40)
        ]
        with patch("vigilancia_boe.obtener_sumario_dia", return_value=items), \
             patch("vigilancia_boe.call_deepseek_api", return_value='{"resultados": []}') as mock_ia:
            vigilancia_boe.detectar_avisos_oficiales(db)

        assert mock_ia.call_count == 1
        contenido_user = mock_ia.call_args.kwargs["messages"][1]["content"]
        titulos_en_prompt = contenido_user.count("Estatuto Básico del empleado público")
        assert titulos_en_prompt == vigilancia_boe._MAX_CANDIDATOS_RELEVANCIA_IA_POR_CICLO


class TestDetectarAvisosInap:
    # Complementa a detectar_avisos_oficiales con una búsqueda web real
    # (INAP/Comisión Permanente de Selección nunca pasa por el sumario del
    # BOE) -- mismo criterio de "nunca publica nada solo, todo pendiente".

    def _resultado(self, url, titulo="Lista de admitidos GACE", snippet="texto..."):
        return {"titulo": titulo, "url": url, "snippet": snippet}

    def test_una_sola_llamada_de_ia_para_todas_las_consultas_del_ciclo(self, db):
        # Las 3 consultas fijas (una por cuerpo) devuelven resultados
        # distintos, pero la clasificación debe hacerse en UNA sola llamada
        # para todos los candidatos del ciclo, no una por consulta.
        with patch("vigilancia_boe.buscar_web_deepseek", side_effect=[
            [self._resultado("https://inap.es/age")],
            [self._resultado("https://inap.es/gace")],
            [self._resultado("https://inap.es/auxiliar")],
        ]) as mock_buscar, patch("vigilancia_boe.call_deepseek_api", return_value='{"resultados": []}') as mock_ia:
            creados = vigilancia_boe.detectar_avisos_inap(db)

        assert creados == 0
        assert mock_buscar.call_count == len(vigilancia_boe._CONSULTAS_VIGILANCIA_INAP)
        mock_ia.assert_called_once()

    def test_resultado_marcado_relevante_crea_aviso_pendiente_con_url_inap(self, db):
        respuesta_ia = (
            '{"resultados": [{"indice": 0, "relevante": true, "oposiciones": ["GACE"], '
            '"tipo": "lista_admitidos", "motivo": "Lista real de admitidos del primer ejercicio"}]}'
        )
        with patch("vigilancia_boe.buscar_web_deepseek", side_effect=[
            [self._resultado("https://inap.es/gace-admitidos")], [], [],
        ]), patch("vigilancia_boe.call_deepseek_api", return_value=respuesta_ia):
            creados = vigilancia_boe.detectar_avisos_inap(db)

        assert creados == 1
        avisos = list(db.collection("avisos_oficiales").stream())
        assert len(avisos) == 1
        d = avisos[0].to_dict()
        assert d["estado"] == "pendiente"
        assert d["url_inap"] == "https://inap.es/gace-admitidos"
        assert d.get("url_boe", "") == ""
        assert d["oposiciones"] == ["GACE"]
        assert d["tipo"] == "lista_admitidos"

    def test_resultado_descartado_por_la_ia_no_crea_aviso(self, db):
        with patch("vigilancia_boe.buscar_web_deepseek", side_effect=[
            [self._resultado("https://foro-opositores.com/comentario")], [], [],
        ]), patch("vigilancia_boe.call_deepseek_api", return_value='{"resultados": [{"indice": 0, "relevante": false}]}'):
            creados = vigilancia_boe.detectar_avisos_inap(db)

        assert creados == 0
        assert list(db.collection("avisos_oficiales").stream()) == []

    def test_no_duplica_una_url_ya_vista_en_una_ejecucion_anterior(self, db):
        db.sembrar(("config", "vigilancia_boe"), {"avisos_inap_urls_vistas": ["https://inap.es/gace-admitidos"]})
        with patch("vigilancia_boe.buscar_web_deepseek", side_effect=[
            [self._resultado("https://inap.es/gace-admitidos")], [], [],
        ]), patch("vigilancia_boe.call_deepseek_api") as mock_ia:
            creados = vigilancia_boe.detectar_avisos_inap(db)

        assert creados == 0
        mock_ia.assert_not_called()  # nada nuevo que clasificar

    def test_url_con_querystring_distinta_se_deduplica_igual(self, db):
        # Misma publicación, con un parámetro de tracking distinto --
        # _normalizar_url debe tratarla como la misma URL ya vista.
        db.sembrar(("config", "vigilancia_boe"), {"avisos_inap_urls_vistas": ["https://inap.es/gace-admitidos"]})
        with patch("vigilancia_boe.buscar_web_deepseek", side_effect=[
            [self._resultado("https://inap.es/gace-admitidos?utm_source=x")], [], [],
        ]), patch("vigilancia_boe.call_deepseek_api") as mock_ia:
            creados = vigilancia_boe.detectar_avisos_inap(db)

        assert creados == 0
        mock_ia.assert_not_called()

    def test_un_fallo_de_busqueda_en_una_consulta_no_rompe_las_demas(self, db):
        respuesta_ia = (
            '{"resultados": [{"indice": 0, "relevante": true, "oposiciones": ["AUXILIAR"], '
            '"tipo": "lista_admitidos", "motivo": "motivo"}]}'
        )
        with patch("vigilancia_boe.buscar_web_deepseek", side_effect=[
            None,  # la primera consulta falla del todo
            [],
            [self._resultado("https://inap.es/auxiliar-admitidos")],
        ]), patch("vigilancia_boe.call_deepseek_api", return_value=respuesta_ia):
            creados = vigilancia_boe.detectar_avisos_inap(db)

        assert creados == 1

    def test_guarda_las_urls_vistas_para_la_siguiente_ejecucion(self, db):
        with patch("vigilancia_boe.buscar_web_deepseek", side_effect=[
            [self._resultado("https://inap.es/age-admitidos")], [], [],
        ]), patch("vigilancia_boe.call_deepseek_api", return_value='{"resultados": [{"indice": 0, "relevante": false}]}'):
            vigilancia_boe.detectar_avisos_inap(db)

        estado = db.leer(("config", "vigilancia_boe"))
        assert "https://inap.es/age-admitidos" in estado["avisos_inap_urls_vistas"]

    SNIPPET_LARGO = "Resolución de la Comisión Permanente de Selección por la que se aprueba la relación de aprobados del ejercicio único del Cuerpo General Auxiliar"

    def test_titulo_generico_sin_resumen_util_no_llega_ni_a_la_ia(self, db):
        # «Detalle de convocatoria» (visto en producción, dic-2026) no dice qué
        # se publica: sin un resumen con contenido, no se evalúa ni se crea.
        with patch("vigilancia_boe.buscar_web_deepseek", side_effect=[
            [self._resultado("https://administracion.gob.es/x?id=1", titulo="Detalle de convocatoria - administracion.gob.es", snippet="Ver")], [], [],
        ]), patch("vigilancia_boe.call_deepseek_api") as mock_ia:
            creados = vigilancia_boe.detectar_avisos_inap(db)
        assert creados == 0
        mock_ia.assert_not_called()
        assert "https://administracion.gob.es/x" in db.leer(("config", "vigilancia_boe"))["avisos_inap_urls_vistas"]

    def test_titulo_generico_con_resumen_usa_el_titulo_descriptivo_de_la_ia(self, db):
        respuesta_ia = (
            '{"resultados": [{"indice": 0, "relevante": true, "duplicado": false, "oposiciones": ["AUXILIAR"], '
            '"tipo": "aprobados", "fecha_publicacion": null, "titulo_descriptivo": "Auxiliar: relación de aprobados del ejercicio único", '
            '"motivo": "motivo"}]}'
        )
        with patch("vigilancia_boe.buscar_web_deepseek", side_effect=[
            [self._resultado("https://administracion.gob.es/x?id=2", titulo="Detalle de convocatoria", snippet=self.SNIPPET_LARGO)], [], [],
        ]), patch("vigilancia_boe.call_deepseek_api", return_value=respuesta_ia):
            creados = vigilancia_boe.detectar_avisos_inap(db)
        assert creados == 1
        d = list(db.collection("avisos_oficiales").stream())[0].to_dict()
        assert d["titulo"] == "Auxiliar: relación de aprobados del ejercicio único"

    def test_enlace_de_portal_no_oficial_se_marca_en_el_resumen(self, db):
        respuesta_ia = (
            '{"resultados": [{"indice": 0, "relevante": true, "duplicado": false, "oposiciones": ["GACE"], '
            '"tipo": "aprobados", "fecha_publicacion": null, "titulo_descriptivo": null, "motivo": "Superan el 2.º ejercicio"}]}'
        )
        with patch("vigilancia_boe.buscar_web_deepseek", side_effect=[
            [self._resultado("https://www.informateoposiciones.es/noticias/gace-segundo", titulo="Cuerpo de Gestión del Estado: superan el segundo ejercicio", snippet=self.SNIPPET_LARGO)], [], [],
        ]), patch("vigilancia_boe.call_deepseek_api", return_value=respuesta_ia):
            assert vigilancia_boe.detectar_avisos_inap(db) == 1
        resumen = list(db.collection("avisos_oficiales").stream())[0].to_dict()["resumen"]
        assert "Fuente NO oficial (informateoposiciones.es)" in resumen

    def test_titulo_generico_sin_titulo_descriptivo_no_crea_aviso(self, db):
        respuesta_ia = '{"resultados": [{"indice": 0, "relevante": true, "oposiciones": ["AUXILIAR"], "tipo": "aprobados", "motivo": "m"}]}'
        with patch("vigilancia_boe.buscar_web_deepseek", side_effect=[
            [self._resultado("https://administracion.gob.es/x?id=3", titulo="Detalle de convocatoria", snippet=self.SNIPPET_LARGO)], [], [],
        ]), patch("vigilancia_boe.call_deepseek_api", return_value=respuesta_ia):
            assert vigilancia_boe.detectar_avisos_inap(db) == 0

    def test_una_url_ya_registrada_en_otro_aviso_se_descarta_sin_llamar_a_la_ia(self, db):
        db.sembrar(("avisos_oficiales", "a1"), {"titulo": "Lista", "estado": "descartado", "url_inap": "https://inap.es/gace-admitidos?utm=1",
                                                "fecha_deteccion": "2026-12-01T10:00:00"})
        with patch("vigilancia_boe.buscar_web_deepseek", side_effect=[[self._resultado("https://inap.es/gace-admitidos")], [], []]), \
             patch("vigilancia_boe.call_deepseek_api") as mock_ia:
            assert vigilancia_boe.detectar_avisos_inap(db) == 0
        mock_ia.assert_not_called()

    def test_la_ia_recibe_los_avisos_ya_registrados_y_los_duplicados_no_se_crean(self, db):
        db.sembrar(("avisos_oficiales", "a1"), {
            "titulo": "Resolución: aprobados del ejercicio único de Auxiliar Administrativo", "tipo": "lista_admitidos",
            "oposiciones": ["AUXILIAR"], "estado": "publicado", "fecha_boe": "20261015", "fecha_deteccion": "2026-10-15T10:00:00",
        })
        respuesta_ia = '{"resultados": [{"indice": 0, "relevante": false, "duplicado": true}]}'
        with patch("vigilancia_boe.buscar_web_deepseek", side_effect=[
            [self._resultado("https://administracion.gob.es/otro?idRegistro=9", titulo="Aprobados del ejercicio único Auxiliar", snippet=self.SNIPPET_LARGO)], [], [],
        ]), patch("vigilancia_boe.call_deepseek_api", return_value=respuesta_ia) as mock_ia:
            creados = vigilancia_boe.detectar_avisos_inap(db)
        assert creados == 0
        prompt = mock_ia.call_args.kwargs["messages"][0]["content"]
        assert "AVISOS YA REGISTRADOS" in prompt and "20261015" in prompt and "aprobados del ejercicio único de Auxiliar" in prompt
        assert "duplicado=true" in prompt

    def test_con_fecha_explicita_se_guarda_confirmada_y_sin_ella_se_marca_no_confirmada(self, db):
        con_fecha = ('{"resultados": [{"indice": 0, "relevante": true, "oposiciones": ["GACE"], "tipo": "lista_admitidos", '
                     '"fecha_publicacion": "20261203", "motivo": "m"}]}')
        sin_fecha = ('{"resultados": [{"indice": 0, "relevante": true, "oposiciones": ["GACE"], "tipo": "lista_admitidos", '
                     '"fecha_publicacion": null, "motivo": "m"}]}')
        for url, respuesta in (("https://inap.es/a", con_fecha), ("https://inap.es/b", sin_fecha)):
            with patch("vigilancia_boe.buscar_web_deepseek", side_effect=[[self._resultado(url, titulo="Lista de admitidos GACE primer ejercicio")], [], []]), \
                 patch("vigilancia_boe.call_deepseek_api", return_value=respuesta):
                vigilancia_boe.detectar_avisos_inap(db)
        por_url = {d.to_dict()["url_inap"]: d.to_dict() for d in db.collection("avisos_oficiales").stream()}
        assert por_url["https://inap.es/a"]["fecha_boe"] == "20261203" and por_url["https://inap.es/a"]["fecha_confirmada"] is True
        assert por_url["https://inap.es/b"]["fecha_confirmada"] is False
        assert por_url["https://inap.es/b"]["fecha_boe"] == datetime.utcnow().strftime("%Y%m%d")

    def test_una_fecha_inventada_en_el_futuro_se_ignora(self, db):
        futura = ('{"resultados": [{"indice": 0, "relevante": true, "oposiciones": ["GACE"], "tipo": "lista_admitidos", '
                  '"fecha_publicacion": "29991231", "motivo": "m"}]}')
        with patch("vigilancia_boe.buscar_web_deepseek", side_effect=[[self._resultado("https://inap.es/c", titulo="Lista de admitidos GACE primer ejercicio")], [], []]), \
             patch("vigilancia_boe.call_deepseek_api", return_value=futura):
            vigilancia_boe.detectar_avisos_inap(db)
        assert list(db.collection("avisos_oficiales").stream())[0].to_dict()["fecha_confirmada"] is False


def test_titulo_generico_reconoce_los_casos_reales_y_deja_pasar_los_buenos():
    f = vigilancia_boe._titulo_generico
    for malo in ("Detalle de convocatoria", "Detalle de empleo - administracion.gob.es", "Resultados", "", "Convocatoria", "Lista admitidos"):
        assert f(malo) is True, malo
    for bueno in ("Resolución por la que se aprueba la lista definitiva de admitidos al Cuerpo General Auxiliar",
                  "Nota de corte del primer ejercicio del Cuerpo de Gestión"):
        assert f(bueno) is False, bueno


def test_los_avisos_del_boe_siguen_siendo_de_fecha_confirmada(db):
    vigilancia_boe._guardar_aviso_oficial(db, "Título", ["AGE"], "convocatoria", "20261126", url="https://boe.es/x")
    assert list(db.collection("avisos_oficiales").stream())[0].to_dict()["fecha_confirmada"] is True


def _get_con_bloques_que_fallan(fecha_ley, ids, llamadas):
    def _get(url, headers=None, timeout=None):
        if "metadatos" in url:
            return _fake_response(_metadatos(fecha_ley))
        if "texto/indice" in url:
            return _fake_response(_indice(ids))
        if "texto/bloque" in url:
            llamadas.append(url.rsplit("/", 1)[1])
            return _respuesta_http_error(400)
        raise AssertionError(f"URL inesperada: {url}")
    return _get


def test_si_los_articulos_no_se_pueden_leer_se_corta_y_no_se_da_la_ley_por_vista(db):
    boe_id, ley = _ley_nueva_con_bloques(db)
    ids = [f"a{n}" for n in range(1, 60)]
    llamadas = []

    with patch("vigilancia_boe.LEYES_VIGILADAS", {boe_id: ley}), \
         patch("vigilancia_boe.requests.get", side_effect=_get_con_bloques_que_fallan("2026-11-19", ids, llamadas)), \
         patch("generador_diff_temario.generar_propuesta_cambio") as mock_generar:
        creadas = vigilancia_boe.detectar_cambios_leyes_vigiladas(db)

    assert creadas == 0
    mock_generar.assert_not_called()
    # No se piden los 59 artículos: tras los fallos seguidos se corta.
    assert len(llamadas) == vigilancia_boe._FALLOS_SEGUIDOS_MAX_BLOQUES
    # Sin fecha vista guardada: la próxima ejecución lo reintenta entero.
    estado = db.leer(("config", "vigilancia_boe")) or {}
    assert boe_id not in (estado.get("leyes_fecha_vista") or {})


def test_repetir_primera_pasada_ignora_una_fecha_vista_guardada_por_un_intento_fallido(db):
    boe_id, ley = _ley_nueva_con_bloques(db)
    ley = {**ley, "repetir_primera_pasada": True}
    db.sembrar(("config", "vigilancia_boe"), {"leyes_fecha_vista": {boe_id: "2026-11-19"}})
    llamadas = []
    versiones = {"a14": ("2026-11-19", "Artículo 14 nuevo."), "a15": ("2015-10-24", "Artículo 15 antiguo.")}

    with patch("vigilancia_boe.LEYES_VIGILADAS", {boe_id: ley}), \
         patch("vigilancia_boe.requests.get", side_effect=_get_con_bloques("2026-11-19", versiones, llamadas)), \
         patch("generador_diff_temario.generar_propuesta_cambio", return_value=_PROPUESTA_PRUEBA) as mock_generar:
        creadas = vigilancia_boe.detectar_cambios_leyes_vigiladas(db)
        # Segunda ejecución: la pasada ya se hizo, vuelve a mandar la fecha vista.
        creadas_2 = vigilancia_boe.detectar_cambios_leyes_vigiladas(db)

    assert creadas == 1
    assert mock_generar.call_args.args[0] == "Artículo 14 nuevo."
    assert creadas_2 == 0
    assert boe_id in db.leer(("config", "vigilancia_boe"))["primera_pasada_hecha"]


def test_el_estatuto_y_la_ley_de_empleo_repiten_su_primera_pasada():
    nuevas = {"BOE-A-2015-11430", "BOE-A-2023-5365"}
    con_repeticion = {b for b, c in vigilancia_boe.LEYES_VIGILADAS.items() if c.get("repetir_primera_pasada")}
    assert con_repeticion == nuevas


def test_el_bloque_se_pide_en_xml_y_se_lee_la_version_mas_reciente():
    xml = (
        '<response><status><code>200</code></status><data><bloque id="a14">'
        '<version fecha_publicacion="20151024"><p class="articulo">Artículo 14.</p><p>Texto <i>viejo</i>.</p></version>'
        '<version fecha_publicacion="20261119"><p class="articulo">Artículo 14.</p><p>Texto  nuevo.</p></version>'
        "</bloque></data></response>"
    )
    resp = MagicMock()
    resp.raise_for_status = MagicMock()
    resp.content = xml.encode("utf-8")
    with patch("vigilancia_boe.requests.get", return_value=resp) as mock_get:
        versiones = vigilancia_boe.obtener_bloque_texto_ley("BOE-A-2015-11430", "a14")

    assert mock_get.call_args.kwargs["headers"] == {"Accept": "application/xml"}
    assert versiones[0] == {"fecha_publicacion": "20261119", "texto": "Artículo 14.\nTexto nuevo."}
    assert versiones[1]["texto"] == "Artículo 14.\nTexto viejo."


def test_el_sumario_de_un_dia_pasado_sin_boe_404_no_es_un_fallo():
    with patch("vigilancia_boe.requests.get", return_value=_respuesta_http_error(404)):
        assert vigilancia_boe.obtener_sumario_dia("20200105") == []


def test_el_sumario_de_hoy_con_404_es_aun_no_publicado_no_un_fallo():
    hoy = vigilancia_boe.datetime.utcnow().strftime("%Y%m%d")
    with patch("vigilancia_boe.requests.get", return_value=_respuesta_http_error(404)):
        assert vigilancia_boe.obtener_sumario_dia(hoy) is vigilancia_boe.SUMARIO_AUN_NO_PUBLICADO


def test_el_sumario_de_hoy_con_503_sigue_siendo_fallo():
    hoy = vigilancia_boe.datetime.utcnow().strftime("%Y%m%d")
    with patch("vigilancia_boe.requests.get", return_value=_respuesta_http_error(503)), \
            patch("vigilancia_boe.time.sleep"):
        assert vigilancia_boe.obtener_sumario_dia(hoy) is None


def test_404_de_hoy_no_registra_problema_ni_avanza_la_fecha(db):
    db.sembrar(("config", "vigilancia_boe"), {"avisos_ultima_fecha_revisada": _fecha_hace(2)})
    vigilancia_boe.PROBLEMAS_EJECUCION.clear()

    def _sumario(fecha):
        if fecha == _fecha_hace(0):
            return vigilancia_boe.SUMARIO_AUN_NO_PUBLICADO
        return []

    with patch("vigilancia_boe.obtener_sumario_dia", side_effect=_sumario):
        vigilancia_boe.detectar_avisos_oficiales(db)

    assert vigilancia_boe.PROBLEMAS_EJECUCION == []
    assert db.leer(("config", "vigilancia_boe"))["avisos_ultima_fecha_revisada"] == _fecha_hace(1)


def test_fallo_real_de_hoy_si_registra_problema(db):
    vigilancia_boe.PROBLEMAS_EJECUCION.clear()
    with patch("vigilancia_boe.obtener_sumario_dia", return_value=None):
        vigilancia_boe.detectar_avisos_oficiales(db)
    assert any("No se pudo consultar el sumario" in p for p in vigilancia_boe.PROBLEMAS_EJECUCION)
    vigilancia_boe.PROBLEMAS_EJECUCION.clear()


def test_ficha_coincide_con_ley_por_numero_o_por_palabras_distintivas():
    f = vigilancia_boe.ficha_coincide_con_ley
    et = "Real Decreto Legislativo 2/2015, texto refundido de la Ley del Estatuto de los Trabajadores"
    assert f("RDL 2/2015 Estatuto de los Trabajadores", et) is True            # mismo número
    assert f("Estatuto de los Trabajadores (texto consolidado)", et) is True   # palabras distintivas
    assert f("Ley 42/2007, del Patrimonio Natural y de la Biodiversidad", et) is False
    assert f("Ley 1/2005, derechos de emisión", "Ley 42/2007, del Patrimonio Natural") is False
    assert f("", et) is None and f(None, et) is None                           # sin título: no se puede juzgar
    assert f("1. SELECCIÓN DE PERSONAL", et) is None                           # epígrafe, no nombre de norma


def test_las_normas_del_temario_de_justicia_estan_vigiladas():
    """Cada norma del BOE que alimenta un tema de Justicia vigila ese tema (derivado de las especificaciones)."""
    from especificaciones_temario import justicia_auxilio, justicia_gestion, justicia_tramitacion

    for oposicion, modulo in (("GESTION_PROCESAL", justicia_gestion), ("TRAMITACION_PROCESAL", justicia_tramitacion),
                              ("AUXILIO_JUDICIAL", justicia_auxilio)):
        for clave, tema in modulo.TEMAS.items():
            bloque_id, tema_id = clave.split("/")
            for fuente in tema["fuentes"]:
                assert (oposicion, bloque_id, tema_id) in vigilancia_boe.LEYES_VIGILADAS[fuente["boe_id"]]["bloque_tema"], (clave, fuente["boe_id"])


def test_el_sumario_del_boe_reconoce_los_cuerpos_de_justicia(db):
    titulo = ("Orden PJC/1/2026, por la que se convocan procesos selectivos para ingreso, por el sistema general de acceso libre, "
              "a los Cuerpos de Gestión Procesal y Administrativa, Tramitación Procesal y Administrativa y Auxilio Judicial")
    with patch("vigilancia_boe.requests.get", return_value=_fake_response(_sumario_con_item("BOE-A-2026-9999", titulo))):
        creados = vigilancia_boe.detectar_avisos_oficiales(db)
    assert creados == 1
    aviso = [d.to_dict() for d in db.collection("avisos_oficiales").stream()][0]
    assert set(aviso["oposiciones"]) == {"GESTION_PROCESAL", "TRAMITACION_PROCESAL", "AUXILIO_JUDICIAL"}


def test_dominio_oficial_distingue_sedes_de_portales_de_noticias():
    assert vigilancia_boe._dominio_oficial("https://sede.inap.gob.es/es/procedimientos/x")
    assert vigilancia_boe._dominio_oficial("https://www.boe.es/diario_boe/x")
    assert vigilancia_boe._dominio_oficial("https://www.mjusticia.gob.es/ciudadania/x")
    assert not vigilancia_boe._dominio_oficial("https://www.informateoposiciones.es/noticias/x")
    assert not vigilancia_boe._dominio_oficial("https://falsoinap.es.example.com/x")
