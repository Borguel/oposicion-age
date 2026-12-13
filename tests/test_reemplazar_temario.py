import pytest

import reemplazar_temario as r
from especificaciones_temario import aux_bloque2
from tests.fakes import FakeFirestore

LARGO = " ".join(["palabra"] * 40)


def _descarga_falsa(boe_id, articulos=None, desde=None, hasta=None):
    pedidos = r.boe_texto._pedidos(articulos) or {1, 2, 3}
    bloques = [(f"a{n}", f"Artículo {n}", f"Artículo {n}. Título {n}.\n{LARGO}") for n in sorted(pedidos)]
    return f"Norma de prueba {boe_id}", bloques, [], []


def _dividir(texto):
    return [{"texto": texto}]


SPEC = {
    "titulo": "Título oficial",
    "propias": [{"titulo": "Propia", "texto": LARGO}],
    "fuentes": [{"boe_id": "X", "norma": "N", "guarda_titulo": "norma de prueba", "articulos": [(1, 3)]}],
}


def test_construir_fichas_ordena_y_numera():
    fichas, inf = r.construir_fichas(SPEC, descargar=_descarga_falsa, dividir=_dividir)
    assert [f["id"] for f in fichas] == ["sub_div_001", "sub_div_002"]
    assert fichas[0]["fuente"] == "Contenido original de la plataforma"
    assert inf["fuentes"][0]["articulos"] == 3


def test_construir_fichas_aborta_si_el_titulo_no_es_el_esperado():
    spec = {**SPEC, "fuentes": [{**SPEC["fuentes"][0], "guarda_titulo": "otra norma"}]}
    with pytest.raises(ValueError):
        r.construir_fichas(spec, descargar=_descarga_falsa, dividir=_dividir)


def test_construir_fichas_aborta_si_faltan_articulos():
    def incompleta(boe_id, articulos=None, desde=None, hasta=None):
        return "Norma de prueba", [("a1", "Artículo 1", "Artículo 1. X\n" + LARGO)], [], []
    with pytest.raises(ValueError):
        r.construir_fichas(SPEC, descargar=incompleta, dividir=_dividir)


def test_aplicar_hace_backup_reemplaza_y_es_idempotente():
    db = FakeFirestore()
    base = ("Temario Auxiliar", "bloque_02", "temas", "tema_01")
    db.sembrar(base, {"titulo": "viejo"})
    for i in range(1, 4):
        db.sembrar(base + ("subbloques", f"sub_div_{i:03d}"), {"titulo": "Epígrafe", "texto": f"viejo {i}"})
    fichas, _ = r.construir_fichas(SPEC, descargar=_descarga_falsa, dividir=_dividir)
    n = r.aplicar(db, "Temario Auxiliar", "bloque_02", "tema_01", "Título oficial", fichas)
    assert n == 3
    assert db.leer(base)["titulo"] == "Título oficial"
    ids = sorted(k[-1] for k in db._store if k[:5] == base + ("subbloques",))
    assert ids == ["sub_div_001", "sub_div_002"]  # la 003 antigua se borra; las demás se sobrescriben
    copias = [k for k in db._store if k[0] == r.COL_BACKUP]
    assert len(copias) == 4  # 3 fichas + el tema
    assert db.leer((r.COL_BACKUP, "Temario_Auxiliar__bloque_02__tema_01__sub_div_003"))["datos"]["texto"] == "viejo 3"


def test_la_especificacion_de_auxiliar_bloque2_esta_completa():
    assert set(aux_bloque2.TEMAS) == {f"bloque_02/tema_0{i}" for i in range(1, 5)}
    for spec in aux_bloque2.TEMAS.values():
        assert spec["titulo"].endswith(".") and spec["fuentes"]
        for f in spec["fuentes"]:
            assert f["boe_id"].startswith("BOE-A-") and f["guarda_titulo"]


def test_seleccion_por_titulo_y_por_tramo():
    filas = [("a1", "Artículo 1. X"), ("t", "TÍTULO I"), ("a1-2", "Artículo 10"), ("a3", "Artículo 3 bis"),
             ("c", "CAPÍTULO IV"), ("a14", "Artículo 14"), ("c2", "CAPÍTULO V"), ("a20", "Artículo 20"), ("da", "Disposición adicional")]
    sel = r.boe_texto.seleccionar
    assert [i for i, _ in sel(filas, "todos")] == ["a1", "a1-2", "a3", "a14", "a20"]
    assert [i for i, _ in sel(filas, [10])] == ["a1-2"]  # el id no es el número: manda el título
    assert [i for i, _ in sel(filas, [(3, 3)])] == ["a3"]
    assert [i for i, _ in sel(filas, None, "^CAPÍTULO IV$", "^CAPÍTULO V$")] == ["a14"]
    with pytest.raises(ValueError):
        sel(filas, None, "^TÍTULO IX$")


def test_detecta_articulos_derogados():
    d = r.boe_texto.esta_derogado
    assert d("Artículo 15. Definición y objeto. (Derogado) Se deroga por la disposición derogatoria única.b) del Real Decreto 951/2005.")
    assert d("Artículos 15 a 24. (Derogados) Se derogan por la disposición derogatoria única.")
    assert not d("Artículo 16. Contestación. " + "texto " * 200 + "(Derogado)")
    assert not d("Artículo 19. Efectos. Las quejas formuladas conforme a lo previsto no tendrán calificación de recurso.")


def test_numero_articulo_en_cifras_y_en_palabras():
    n = r.boe_texto.numero_articulo
    assert n("Artículo 16 bis") == 16 and n("Artículos 15 a 24") == 15
    assert n("Artículo primero") == 1 and n("Artículo cuarenta y ocho") == 48
    assert n("Artículo ciento veintidós") == 122 and n("Artículo doscientos dieciséis bis 4") == 216
    assert n("Artículo veintiuno") == 21 and n("Artículo trescientos") == 300
    assert n("Artículo sesenta y uno sexies") == 61
    assert n("Disposición adicional primera") is None


def test_ordenes_con_apartados_ordinales_se_cargan_con_todos():
    filas = [("a", "Primero"), ("b", "Segundo"), ("c", "Duodécimo"), ("d", "ANEXO I"), ("e", "Artículo único")]
    assert [i for i, _ in r.boe_texto.seleccionar(filas, "todos")] == ["a", "b", "c", "e"]
    assert r.boe_texto.seleccionar(filas, [1]) == []  # con artículos concretos no entran


def test_seleccionar_copias_por_prefijo_titulo_y_articulos():
    origen = [
        ("sub_ue_002", {"titulo": "TUE", "texto": "Artículo 15\nTexto"}),
        ("sub_ue_001", {"titulo": "TUE", "texto": "Artículo 13\nTexto"}),
        ("sub_div_001", {"titulo": "Otra", "texto": "Artículo 13\nTexto"}),
    ]
    sel = r.seleccionar_copias(origen, {"coleccion": "c", "bloque": "b", "tema": "t", "prefijo_id": "sub_ue_", "minimo": 2})
    assert [i for i, _ in sel] == ["sub_ue_001", "sub_ue_002"]  # ordenadas por id
    sel = r.seleccionar_copias(origen, {"coleccion": "c", "bloque": "b", "tema": "t", "articulos": [15], "titulo_contiene": "tue"})
    assert [i for i, _ in sel] == ["sub_ue_002"]


def test_seleccionar_copias_falla_si_hay_menos_de_las_esperadas():
    import pytest
    with pytest.raises(ValueError):
        r.seleccionar_copias([("a", {"titulo": "x", "texto": ""})], {"coleccion": "c", "bloque": "b", "tema": "t", "prefijo_id": "z", "minimo": 1})


def test_construir_fichas_con_copias():
    spec = {"propias": [], "copias": [{"coleccion": "c", "bloque": "b", "tema": "t", "prefijo_id": "sub_ue_", "minimo": 1}], "fuentes": []}
    fichas, _ = r.construir_fichas(spec, dividir=lambda t: [], leer_origen=lambda c, b, t: [("sub_ue_001", {"titulo": "TUE", "texto": "Artículo 13\nx"})])
    assert len(fichas) == 1 and fichas[0]["id"] == "sub_div_001" and "sub_ue_001" in fichas[0]["fuente"]


def test_seleccion_apartados_numerados_y_art_abreviado():
    import boe_texto
    filas = [("a", "1"), ("b", "2"), ("c", "Disposición adicional"), ("d", "Art 3"), ("e", "Art 4")]
    assert [i for i, _ in boe_texto.seleccionar(filas, "todos")] == ["a", "b", "d", "e"]
    assert [i for i, _ in boe_texto.seleccionar(filas, [(3, 3)])] == ["d"]


def test_conservar_fichas_existentes_por_titulo_y_prefijo_distinto():
    db = FakeFirestore()
    base = db.collection("Temario GACE").document("bloque_06").collection("temas").document("tema_05")
    base.set({"titulo": "viejo"})
    subs = base.collection("subbloques")
    subs.document("sub_div_001").set({"titulo": "Orden EHA/1037/2010 plan contable", "texto": "a"})
    subs.document("sub_div_002").set({"titulo": "Real Decreto Legislativo 8/2015 LGSS", "texto": "b"})
    spec = {"propias": [{"titulo": "Propia", "texto": "x"}], "fuentes": [], "conservar": ["Orden EHA/1037/2010"]}
    fichas, _ = r.construir_fichas(spec, dividir=lambda t: [])
    assert fichas[0]["id"] == "sub_n_001"  # no pisa los ids antiguos de las fichas conservadas
    r.aplicar(db, "Temario GACE", "bloque_06", "tema_05", "nuevo", fichas, spec["conservar"])
    ids = {d.id for d in subs.stream()}
    assert ids == {"sub_div_001", "sub_n_001"}  # se conserva la de la Orden, se borra la de la LGSS
    r.aplicar(db, "Temario GACE", "bloque_06", "tema_05", "nuevo", fichas, spec["conservar"])  # idempotente
    assert {d.id for d in subs.stream()} == {"sub_div_001", "sub_n_001"}


def test_aplicar_crea_bloque_y_tema_solo_si_se_pide_el_alta():
    db = FakeFirestore()
    fichas = [{"id": "sub_div_001", "titulo": "t", "texto": "x", "fuente": "f"}]
    with pytest.raises(ValueError):
        r.aplicar(db, "Temario Nuevo", "bloque_01", "tema_01", "Tema uno", fichas)
    r.aplicar(db, "Temario Nuevo", "bloque_01", "tema_01", "Tema uno", fichas, None, {"bloque_01": "Bloque uno"})
    assert db.collection("Temario Nuevo").document("bloque_01").get().to_dict()["titulo"] == "Bloque uno"
    tema = db.collection("Temario Nuevo").document("bloque_01").collection("temas").document("tema_01")
    assert tema.get().to_dict()["titulo"] == "Tema uno"
    assert [d.id for d in tema.collection("subbloques").stream()] == ["sub_div_001"]


def test_copias_excluyen_por_titulo():
    origen = [("sub_1", {"titulo": "Internet", "texto": "a"}), ("sub_2", {"titulo": "Asistentes de IA: qué son", "texto": "b"})]
    sel = r.seleccionar_copias(origen, {"coleccion": "c", "bloque": "b", "tema": "t", "prefijo_id": "sub_", "titulo_excluye": "Asistentes de IA", "minimo": 1})
    assert [i for i, _ in sel] == ["sub_1"]


def test_los_tres_cuerpos_de_justicia_cuadran_con_el_programa_oficial():
    from especificaciones_temario import justicia_auxilio, justicia_gestion, justicia_tramitacion
    assert len(justicia_gestion.TEMAS) == 68 and len(justicia_tramitacion.TEMAS) == 37 and len(justicia_auxilio.TEMAS) == 26
    for m in (justicia_gestion, justicia_tramitacion, justicia_auxilio):
        for spec in m.TEMAS.values():
            assert spec["titulo"] and (spec["fuentes"] or spec["copias"])


def test_bloques_plurales_cubren_varios_articulos():
    import boe_texto
    assert boe_texto.numeros_articulo("Artículos 49 y 50") == {49, 50}
    assert boe_texto.numeros_articulo("Artículos 3, 4 y 5") == {3, 4, 5}
    assert boe_texto.numeros_articulo("Artículo 16 bis") == {16}
    filas = [("a", "Artículos 49 y 50"), ("b", "Artículo 51")]
    assert [i for i, _ in boe_texto.seleccionar(filas, [(50, 50)])] == ["a"]


def test_tramo_derogado_agrupado_en_un_bloque_resumen_cuenta_como_cubierto():
    import boe_texto
    assert boe_texto.numeros_articulo("Artículos 47 a 50") == {47, 48, 49, 50}
    filas = [("a", "Artículo 46"), ("b", "Artículos 47 a 50"), ("c", "Artículo 51")]
    elegidos = boe_texto.seleccionar(filas, [(46, 51)])
    assert [i for i, _ in elegidos] == ["a", "c"]
    cubiertos = set().union(*(boe_texto.numeros_articulo(t) for _, t in elegidos))
    assert [i for i, _ in boe_texto.rangos_pendientes(filas, [(46, 51)], cubiertos)] == ["b"]


def test_bloque_resumen_con_guion_cubre_su_rango():
    import boe_texto
    assert boe_texto.numeros_articulo("Artículos 48 - 50") == {48, 49, 50}
    filas = [("a", "Artículo 47"), ("b", "Artículos 48 - 50"), ("c", "Artículo 51")]
    elegidos = boe_texto.seleccionar(filas, [(47, 51)])
    assert [i for i, _ in elegidos] == ["a", "c"]
    cubiertos = set().union(*(boe_texto.numeros_articulo(t) for _, t in elegidos))
    assert [i for i, _ in boe_texto.rangos_pendientes(filas, [(47, 51)], cubiertos)] == ["b"]


def test_documentos_oficiales_de_justicia_cargados_como_fichas_propias():
    import re
    from especificaciones_temario import contenido_justicia_documentos as d
    carta = "\n".join(f["texto"] for f in d.CARTA_DERECHOS)
    derechos = {int(n) for n in re.findall(r"(?m)^(\d{1,2})\.\s?(?=[A-Z])", carta) if int(n) <= 41}
    assert derechos == set(range(1, 42))
    jp = "\n".join(f["texto"] for f in d.REGLAMENTO_JUECES_DE_PAZ)
    assert [int(n) for n in re.findall(r"(?m)^Artículo (\d+)\.", jp)] == list(range(1, 33))
    assert "Los Jueces de Paz no podrán pertenecer a partidos políticos" in jp  # corrección de errores BOE-A-1996-3685
    for f in d.CARTA_DERECHOS + d.REGLAMENTO_JUECES_DE_PAZ:
        assert f["fuente"] and 0 < len(f["titulo"]) <= 120 and len(f["texto"]) > 1000


def test_solo_acepta_varias_rutas_separadas_por_comas():
    spec = {"propias": [{"titulo": "x", "texto": "y", "fuente": "Fuente real"}], "fuentes": []}
    fichas, _ = r.construir_fichas(spec, dividir=lambda t: [])
    assert fichas[0]["fuente"] == "Fuente real"


def test_limpiar_huerfanos_guarda_copia_y_borra_solo_lo_que_sobra():
    db = FakeFirestore()
    col = db.collection("Temario Nuevo")
    col.document("bloque_01").set({"titulo": "B1"})
    col.document("bloque_02").set({"titulo": "B2 antiguo"})
    for b, t in (("bloque_01", "tema_01"), ("bloque_01", "tema_02"), ("bloque_02", "tema_01")):
        ref = col.document(b).collection("temas").document(t)
        ref.set({"titulo": f"{b}/{t}"})
        ref.collection("subbloques").document("sub_div_001").set({"titulo": "f", "texto": "x"})
    sobran_temas, sobran_bloques = r.huerfanos(db, "Temario Nuevo", ["bloque_01/tema_01"])
    assert sorted(sobran_temas) == [("bloque_01", "tema_02"), ("bloque_02", "tema_01")] and sobran_bloques == ["bloque_02"]
    n = r.limpiar_huerfanos(db, "Temario Nuevo", sobran_temas, sobran_bloques)
    assert n == 2
    assert [d.id for d in col.stream()] == ["bloque_01"]
    assert [d.id for d in col.document("bloque_01").collection("temas").stream()] == ["tema_01"]
    assert len(list(db.collection(r.COL_BACKUP).stream())) == 4  # 2 fichas + 2 temas
