import pytest

import completar_temario_auxiliar as c
from tests.fakes import FakeFirestore

LARGO = " ".join(["texto"] * 60)


def _db():
    db = FakeFirestore()
    # TUE de GACE: arts. 13..19 repartidos como en producción
    for tema, sub, art in c.FUENTES_UE:
        db.sembrar(("Temario GACE", "bloque_02", "temas", tema, "subbloques", sub),
                   {"titulo": "Tratado de la Unión Europea (TUE)", "texto": f"Artículo {art}\n{LARGO}"})  # el TUE no lleva punto
    db.sembrar((c.COL, c.BLOQUE, "temas", "tema_10"), {"titulo": "Unión Europea y sus instituciones."})
    db.sembrar((c.COL, c.BLOQUE, "temas", "tema_11"), {"titulo": "Funcionamiento electrónico del sector público."})
    t4 = (c.COL, c.BLOQUE, "temas", "tema_04", "subbloques")
    db.sembrar(t4 + ("sub_div_001",), {"titulo": "Ley 29/1998, de 13 de julio, reguladora", "texto": f"Artículo 18.\n{LARGO}\nArtículo 19.\n{LARGO}"})
    db.sembrar(t4 + ("sub_div_002",), {"titulo": "Ley 29/1998, de 13 de julio, reguladora", "texto": f"Artículo 90.\n{LARGO}"})
    db.sembrar(t4 + ("sub_div_003",), {"titulo": "Ley Orgánica 6/1985, del Poder Judicial", "texto": f"Artículo 18.\n{LARGO}"})
    return db


def test_fichas_ue_copia_el_tue_13_a_19():
    fichas = c.fichas_ue(_db())
    assert [f["id"] for f in fichas] == [f"sub_ue_{i:03d}" for i in range(1, 8)]
    assert "TUE art. 14" in fichas[1]["fuente"]


def test_fichas_ue_rechaza_origen_inesperado():
    db = _db()
    db.sembrar(("Temario GACE", "bloque_02", "temas", "tema_03", "subbloques", "sub_div_001"),
               {"titulo": "Tratado de la Unión Europea (TUE)", "texto": "Artículo 99."})
    with pytest.raises(ValueError):
        c.fichas_ue(db)


def test_fichas_ljca_solo_selecciona_la_ley_29_1998_con_los_articulos_pedidos():
    fichas = c.fichas_ljca(_db())
    assert [f["id"] for f in fichas] == ["sub_cca_001"]
    assert fichas[0]["_arts"] == [18, 19]
    assert fichas[0]["fuente"].endswith("tema_04/sub_div_001")


def test_titulo_con_guarda():
    db = _db()
    assert c.comprobar_titulo(db, "tema_11", "Funcionamiento electrónico", c.TITULO_T11).startswith("Funcionamiento")
    db.sembrar((c.COL, c.BLOQUE, "temas", "tema_11"), {"titulo": "Otra cosa distinta"})
    with pytest.raises(ValueError):
        c.comprobar_titulo(db, "tema_11", "Funcionamiento electrónico", c.TITULO_T11)


def test_subir_es_idempotente_y_actualiza_el_titulo():
    db = _db()
    fichas = c.fichas_ue(db)
    c.subir(db, "tema_10", fichas, c.TITULO_T10)
    c.subir(db, "tema_10", fichas, c.TITULO_T10)
    ids = sorted(k[-1] for k in db._store if k[:5] == (c.COL, c.BLOQUE, "temas", "tema_10", "subbloques"))
    assert ids == [f"sub_ue_{i:03d}" for i in range(1, 8)]
    assert db.leer((c.COL, c.BLOQUE, "temas", "tema_10"))["titulo"] == c.TITULO_T10
