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
