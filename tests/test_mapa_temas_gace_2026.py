from mapa_temas_gace_2026 import MAPA_BLOQUE_IV, TEMA_NUEVO_IA, es_ficha_de_admin_electronica, traducir_tema_id


def test_el_mapa_cubre_los_13_temas_viejos_y_deja_libre_el_12_nuevo():
    assert sorted(MAPA_BLOQUE_IV) == list(range(1, 14))
    destinos = set(MAPA_BLOQUE_IV.values())
    assert destinos == set(range(1, 14)) - {TEMA_NUEVO_IA}


def test_la_fusion_de_fuentes_y_ley_es_el_unico_destino_repetido():
    destinos = list(MAPA_BLOQUE_IV.values())
    repetidos = {d for d in destinos if destinos.count(d) > 1}
    assert repetidos == {1}


def test_traducir():
    assert traducir_tema_id("bloque_04-tema_02") == "bloque_04-tema_01"
    assert traducir_tema_id("bloque_04-tema_03") == "bloque_04-tema_02"
    assert traducir_tema_id("bloque_04-tema_12") == "bloque_04-tema_11"
    assert traducir_tema_id("bloque_04-tema_13") == "bloque_04-tema_13"
    assert traducir_tema_id("bloque_03-tema_01") == "bloque_03-tema_01"
    assert traducir_tema_id("") == ""


def test_fichas_de_admin_electronica():
    assert es_ficha_de_admin_electronica("Real Decreto 203/2021, de 30 de marzo, por el que...")
    assert es_ficha_de_admin_electronica("Orden HAP/1949/2014, de 13 de octubre, por la que se regula el Punto de Acceso General")
    assert not es_ficha_de_admin_electronica("Ley 27/2022, de 20 de diciembre, ...")


def test_vigilancia_usa_la_numeracion_2026_de_gace():
    from vigilancia_boe import LEYES_VIGILADAS

    for id_boe, cfg in LEYES_VIGILADAS.items():
        gace = [(b, t) for op, b, t in cfg["bloque_tema"] if op == "GACE"]
        for b, t in gace:
            assert 1 <= int(t.split("_")[1]) <= (13 if b == "bloque_04" else 13), (id_boe, b, t)
    def temas(id_boe):
        return {(b, t) for op, b, t in LEYES_VIGILADAS[id_boe]["bloque_tema"] if op == "GACE"}
    # Administración electrónica: ya en el nuevo IV.12
    for id_boe in ("BOE-A-2010-1331", "BOE-A-2014-10908", "BOE-A-2021-5032"):
        assert temas(id_boe) == {("bloque_04", "tema_12")}, id_boe
    # Ley de Expropiación Forzosa: IV.8 -> IV.7; LCSP: IV.5/IV.6 -> IV.4/IV.5; contencioso sigue en IV.13
    assert temas("BOE-A-1954-15431") == {("bloque_04", "tema_07")}
    assert temas("BOE-A-2017-12902") == {("bloque_04", "tema_04"), ("bloque_04", "tema_05")}
    assert temas("BOE-A-1998-16718") == {("bloque_04", "tema_13")}


def test_mapas_de_examenes_ya_en_numeracion_2026():
    import collections
    import glob
    import json

    c = collections.Counter()
    for f in glob.glob("datos_examenes/gacel_*_temas.json"):
        c.update(json.load(open(f, encoding="utf-8")).values())
    # IV.11 es ahora «derechos de los ciudadanos» (25 preguntas, antes IV.12) e IV.12 solo Admin. electrónica.
    assert c["bloque_04-tema_11"] == 25
    assert 8 <= c["bloque_04-tema_12"] <= 20
    assert c["bloque_03-tema_01"] == 24
