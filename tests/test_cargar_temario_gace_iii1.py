import pytest

import cargar_temario_gace_iii1 as c
from tests.fakes import FakeFirestore

LARGO = " ".join(["palabra"] * 60)


def _db_con_agenda():
    db = FakeFirestore()
    for sub_id, titulo in c.FICHAS_AGENDA.items():
        db.sembrar((c.COL_AGE, "bloque_01", "temas", "tema_06", "subbloques", sub_id), {"titulo": titulo, "texto": f"{titulo} {LARGO}"})
    db.sembrar((c.COL_GACE, "bloque_03", "temas", "tema_01", "subbloques", "sub_div_001"), {"titulo": "Ley 27/2022", "texto": "x"})
    return db


def test_fichas_agenda_copia_con_ids_y_titulos_nuevos():
    fichas = c.fichas_agenda(_db_con_agenda())
    assert [f["id"] for f in fichas] == [f"sub_ad_{i:03d}" for i in range(1, 8)]
    assert fichas[0]["titulo"] == "Agenda Digital España 2026"
    assert fichas[1]["titulo"] == "Agenda España Digital 2026: Ejes estratégicos"
    assert fichas[0]["fuente"].startswith("Copia de Temario AGE/bloque_01/tema_06/")


def test_fichas_agenda_rechaza_origen_inesperado():
    db = _db_con_agenda()
    db.sembrar((c.COL_AGE, "bloque_01", "temas", "tema_06", "subbloques", "sub_div_05"), {"titulo": "Otra cosa", "texto": LARGO})
    with pytest.raises(ValueError):
        c.fichas_agenda(db)


def test_subir_es_idempotente_y_no_toca_otras_fichas():
    db = _db_con_agenda()
    fichas = c.fichas_agenda(db) + [{"id": "sub_ain_001", "titulo": "RD", "texto": LARGO, "fuente": "BOE"}]
    c.subir(db, fichas)
    c.subir(db, fichas)
    ref = (c.COL_GACE, "bloque_03", "temas", "tema_01", "subbloques")
    ids = sorted(k[-1] for k in db._store if k[:5] == ref)
    assert ids == ["sub_ad_001", "sub_ad_002", "sub_ad_003", "sub_ad_004", "sub_ad_005", "sub_ad_006", "sub_ad_007",
                   "sub_ain_001", "sub_div_001"]
    assert db.leer(ref + ("sub_div_001",))["texto"] == "x"


def test_fichas_ain_valida_el_titulo_y_el_tamano(monkeypatch):
    # tiktoken necesita bajar su vocabulario de la red: se sustituye el contador (como el resto de la suite).
    import cargar_temario_boe
    monkeypatch.setattr(cargar_temario_boe, "contar_tokens", lambda t: len(t.split()))
    articulos = "\n\n".join(f"Artículo {i}. Título {i}.\n" + LARGO + " " + LARGO for i in range(1, 12))
    titulo = "Real Decreto 931/2017, de 27 de octubre, por el que se regula la Memoria del Análisis de Impacto Normativo."
    monkeypatch.setattr(c, "texto_consolidado", lambda boe_id: (titulo, articulos, []))
    fichas, omitidos = c.fichas_ain("BOE-A-2017-X")
    assert fichas and fichas[0]["id"] == "sub_ain_001" and fichas[0]["titulo"].startswith("Real Decreto 931/2017")
    monkeypatch.setattr(c, "texto_consolidado", lambda boe_id: ("Ley 9/2017, de Contratos", articulos, []))
    with pytest.raises(ValueError):
        c.fichas_ain("BOE-A-2017-12902")
    monkeypatch.setattr(c, "texto_consolidado", lambda boe_id: (titulo, "Artículo 1. Poco.", []))
    with pytest.raises(ValueError):
        c.fichas_ain("BOE-A-2017-X")
