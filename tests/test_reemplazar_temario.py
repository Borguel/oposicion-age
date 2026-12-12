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
