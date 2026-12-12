"""Migración de la numeración de GACE (migrar_temas_gace_2026.py) contra el
doble de Firestore en memoria: ida, repetición y vuelta atrás."""
import copy

import pytest

import migrar_temas_gace_2026 as mig
from tests.fakes import FakeFirestore

T = "Temario GACE"


def _sembrar(db):
    db.sembrar((T, "bloque_04"), {"titulo": "Derecho administrativo general"})
    db.sembrar((T, "bloque_03"), {"titulo": "Políticas públicas"})
    for n in range(1, 14):
        t = f"tema_{n:02d}"
        db.sembrar((T, "bloque_04", "temas", t), {"titulo": f"viejo {n}", "publicado": True})
        db.sembrar((T, "bloque_04", "temas", t, "subbloques", "sub_div_001"), {"titulo": f"Ficha vieja {n}", "texto": f"texto {n}"})
    db.sembrar((T, "bloque_04", "temas", "tema_01", "subbloques", "sub_div_002"), {"titulo": "Ficha vieja 1b", "texto": "t1b"})
    db.sembrar((T, "bloque_03", "temas", "tema_01"), {"titulo": "III.1 viejo", "publicado": True})
    normas = ["Ley 27/2022", "Real Decreto 4/2010", "Real Decreto 203/2021", "Real Decreto 951/2005", "Ley 9/2025"]
    for i, norma in enumerate(normas, 1):
        db.sembrar((T, "bloque_03", "temas", "tema_01", "subbloques", f"sub_div_{i:03d}"),
                   {"titulo": f"{norma}, de tal", "texto": f"texto {norma}"})
    # exámenes oficiales
    db.sembrar((mig.COL_EXAMENES, "e1"), {"pregunta": "¿Qué es una sede electrónica?", "opciones": {"A": "x"}, "tema_id": "bloque_03-tema_01"})
    db.sembrar((mig.COL_EXAMENES, "e2"), {"pregunta": "Cartas de servicios (RD 951/2005)", "opciones": {"A": "x"}, "tema_id": "bloque_03-tema_01"})
    db.sembrar((mig.COL_EXAMENES, "e3"), {"pregunta": "El reglamento", "opciones": {}, "tema_id": "bloque_04-tema_03"})
    db.sembrar((mig.COL_EXAMENES, "e4"), {"pregunta": "Constitución", "opciones": {}, "tema_id": "bloque_01-tema_01"})
    # banco IA
    db.sembrar((mig.COL_BANCO, "b1"), {
        "pregunta": "¿Qué dice el art. 13?", "opciones": {}, "tema_id": "bloque_03-tema_01",
        "fichas_origen": ["bloque_03-tema_01-sub_div_003"],
        "fuentes": [{"norma": "RD 203/2021", "ficha": "bloque_03-tema_01-sub_div_003"}]})
    db.sembrar((mig.COL_BANCO, "b2"), {
        "pregunta": "Ley de evaluación", "opciones": {}, "tema_id": "bloque_03-tema_01",
        "fichas_origen": ["bloque_03-tema_01-sub_div_001"], "fuentes": []})
    db.sembrar((mig.COL_BANCO, "b3"), {
        "pregunta": "La ley", "opciones": {}, "tema_id": "bloque_04-tema_02",
        "fichas_origen": ["bloque_04-tema_02-sub_div_001"],
        "fuentes": [{"ficha": "bloque_04-tema_02-sub_div_001"}]})
    # usuarios
    db.sembrar(("usuarios", "u1"), {"estadisticas": {"GACE": {
        "rendimiento_por_tema": {"bloque_04-tema_01": {"aciertos": 2, "fallos": 1, "blancos": 0},
                                 "bloque_04-tema_02": {"aciertos": 3, "fallos": 0, "blancos": 1},
                                 "bloque_04-tema_12": {"aciertos": 4, "fallos": 4, "blancos": 0},
                                 "bloque_03-tema_01": {"aciertos": 1, "fallos": 1, "blancos": 1}},
        "temas_test": ["bloque_04-tema_01", "bloque_04-tema_02", "bloque_04-tema_12"]}}})
    db.sembrar(("usuarios", "u1", "tests", "t1"), {
        "oposicion": "GACE", "temas": ["bloque_04-tema_02", "bloque_04-tema_05"],
        "preguntas": [{"pregunta": "a", "tema_id": "bloque_04-tema_02"}, {"pregunta": "b", "tema_id": "bloque_04-tema_05"},
                      {"pregunta": "c", "tema_id": "bloque_03-tema_01"}]})
    db.sembrar(("usuarios", "u1", "preguntas_falladas", "f1"), {
        "oposicion": "GACE", "tema_id": "bloque_03-tema_01", "pregunta": "firma electrónica avanzada", "opciones": {}})
    db.sembrar(("usuarios", "u1", "preguntas_favoritas", "v1"), {
        "oposicion": "GACE", "tema_id": "bloque_04-tema_12", "pregunta": "x", "opciones": {}})
    db.sembrar(("usuarios", "u2"), {"estadisticas": {"AGE": {"rendimiento_por_tema": {"bloque_04-tema_02": {"aciertos": 1}}}}})
    db.sembrar(("temario_historial", "h1"), {"oposicion": "GACE", "bloque_id": "bloque_04", "tema_id": "tema_05",
                                             "chunk_id": "sub_div_001", "tema_ruta": "GACE/bloque_04/tema_05"})


@pytest.fixture
def db():
    d = FakeFirestore()
    _sembrar(d)
    return d


def _foto(db):
    return copy.deepcopy({k: v for k, v in db._store.items() if k[0] != mig.COL_BACKUP})


def test_preview_no_escribe_nada(db):
    antes = copy.deepcopy(db._store)
    informe = mig.migrar(db, subir=False)
    assert db._store == antes
    assert informe["modo"] == "PREVIEW" and informe["operaciones"]["set"] > 0


def test_migracion_completa(db):
    mig.migrar(db, subir=True)
    leer = db.leer
    # temario: la ley (antes IV.2) se fusiona en IV.1; el reglamento (antes IV.3) pasa a IV.2
    assert leer((T, "bloque_04", "temas", "tema_01", "subbloques", "sub_div_003"))["texto"] == "texto 2"
    assert leer((T, "bloque_04", "temas", "tema_02", "subbloques", "sub_div_001"))["texto"] == "texto 3"
    assert leer((T, "bloque_04", "temas", "tema_11", "subbloques", "sub_div_001"))["texto"] == "texto 12"
    assert leer((T, "bloque_04", "temas", "tema_13", "subbloques", "sub_div_001"))["texto"] == "texto 13"
    assert leer((T, "bloque_04", "temas", "tema_02"))["titulo"] == "viejo 3"
    assert leer((T, "bloque_04", "temas", "tema_01"))["titulo"] == mig.TITULO_IV_1
    # nuevo IV.12: 2 fichas de Admin. electrónica (ENI + RD 203/2021) + 4 de IA
    iv12 = [k for k in db._store if k[:5] == (T, "bloque_04", "temas", "tema_12", "subbloques")]
    ids = sorted(k[-1] for k in iv12)
    assert ids == ["sub_div_001", "sub_div_002", "sub_ia_001", "sub_ia_002", "sub_ia_003", "sub_ia_004"]
    assert leer((T, "bloque_04", "temas", "tema_12"))["titulo"] == mig.TITULO_IV_12
    # III.1: se quedan 3 fichas y cambia el título
    iii1 = [k[-1] for k in db._store if k[:5] == (T, "bloque_03", "temas", "tema_01", "subbloques")]
    assert sorted(iii1) == ["sub_div_001", "sub_div_004", "sub_div_005"]
    assert leer((T, "bloque_03", "temas", "tema_01"))["titulo"] == mig.TITULO_III_1
    # preguntas
    assert leer((mig.COL_EXAMENES, "e1"))["tema_id"] == "bloque_04-tema_12"
    assert leer((mig.COL_EXAMENES, "e2"))["tema_id"] == "bloque_03-tema_01"
    assert leer((mig.COL_EXAMENES, "e3"))["tema_id"] == "bloque_04-tema_02"
    assert leer((mig.COL_EXAMENES, "e3"))["tema_id_antes"] == "bloque_04-tema_03"
    assert leer((mig.COL_EXAMENES, "e4")).get("programa_2026") is None
    b1, b2, b3 = (leer((mig.COL_BANCO, x)) for x in ("b1", "b2", "b3"))
    assert b1["tema_id"] == "bloque_04-tema_12" and b1["fichas_origen"] == ["bloque_04-tema_12-sub_div_002"]
    assert b1["fuentes"][0]["ficha"] == "bloque_04-tema_12-sub_div_002"
    assert b2["tema_id"] == "bloque_03-tema_01" and b2["fichas_origen"] == ["bloque_03-tema_01-sub_div_001"]
    assert b3["tema_id"] == "bloque_04-tema_01" and b3["fichas_origen"] == ["bloque_04-tema_01-sub_div_003"]


def test_usuarios_se_reetiquetan_sin_perder_datos(db):
    mig.migrar(db, subir=True)
    stats = db.leer(("usuarios", "u1"))["estadisticas"]["GACE"]
    r = stats["rendimiento_por_tema"]
    assert r["bloque_04-tema_01"] == {"aciertos": 5, "fallos": 1, "blancos": 1}  # IV.1 + IV.2 sumados
    assert r["bloque_04-tema_11"] == {"aciertos": 4, "fallos": 4, "blancos": 0}  # antes IV.12
    assert r["bloque_03-tema_01"] == {"aciertos": 1, "fallos": 1, "blancos": 1}
    assert stats["temas_test"] == ["bloque_04-tema_01", "bloque_04-tema_11"]
    assert stats["rendimiento_por_tema_antes_2026"]["bloque_04-tema_02"]["aciertos"] == 3
    test = db.leer(("usuarios", "u1", "tests", "t1"))
    assert [p["tema_id"] for p in test["preguntas"]] == ["bloque_04-tema_01", "bloque_04-tema_04", "bloque_03-tema_01"]
    assert db.leer(("usuarios", "u1", "preguntas_falladas", "f1"))["tema_id"] == "bloque_04-tema_12"
    assert db.leer(("usuarios", "u1", "preguntas_favoritas", "v1"))["tema_id"] == "bloque_04-tema_11"
    # otra oposición: intacta
    assert db.leer(("usuarios", "u2"))["estadisticas"]["AGE"]["rendimiento_por_tema"] == {"bloque_04-tema_02": {"aciertos": 1}}
    h = db.leer(("temario_historial", "h1"))
    assert h["tema_id"] == "tema_04" and h["tema_ruta"] == "GACE/bloque_04/tema_04"


def test_no_se_puede_migrar_dos_veces(db):
    mig.migrar(db, subir=True)
    with pytest.raises(SystemExit):
        mig.migrar(db, subir=True)


def test_reintento_forzado_no_duplica_efectos(db):
    mig.migrar(db, subir=True)
    despues = _foto(db)
    mig.migrar(db, subir=True, forzar=True)
    assert _foto(db) == despues


def test_deshacer_devuelve_el_estado_original(db):
    antes = _foto(db)
    mig.migrar(db, subir=True)
    assert _foto(db) != antes
    mig.deshacer(db)
    despues = _foto(db)
    for clave in antes:
        assert despues.get(clave) == antes[clave], clave
    assert set(despues) == set(antes)


def test_la_copia_de_seguridad_se_hace_una_sola_vez(db):
    mig.hacer_backup(db)
    n = sum(1 for k in db._store if k[0] == mig.COL_BACKUP)
    assert mig.hacer_backup(db) is False
    assert sum(1 for k in db._store if k[0] == mig.COL_BACKUP) == n


def test_clasificador():
    assert mig.es_pregunta_admin_electronica({"pregunta": "La notificación electrónica en sede...", "opciones": {}})
    assert not mig.es_pregunta_admin_electronica({"pregunta": "Marco Común de Evaluación (CAF)", "opciones": {"A": "calidad"}})


def test_archivos_de_examenes_sin_escribir():
    cambios = mig.actualizar_archivos_de_examenes(escribir=False)
    assert cambios and sum(cambios.values()) > 200  # ~275 del bloque IV + ~12 de III.1 hoy
