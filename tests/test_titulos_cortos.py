"""Títulos cortos de los temas para los selectores."""
import utils
from especificaciones_temario import justicia_comun as c
from especificaciones_temario import titulos_cortos as tc


class _Doc:
    def __init__(self, id_, datos, hijos=None):
        self.id, self._d, self._h = id_, datos, hijos or {}

    def to_dict(self):
        return self._d


class _Col:
    def __init__(self, docs):
        self._docs = docs

    def stream(self):
        return list(self._docs)

    def document(self, id_):
        return next(d for d in self._docs if d.id == id_)

    def collection(self, nombre):
        return self


class _Doc2(_Doc):
    def collection(self, nombre):
        return _Col(self._h[nombre])


class _Db:
    def __init__(self, bloques):
        self._b = bloques

    def collection(self, nombre):
        return _Col(self._b)


def test_selector_muestra_titulo_corto_y_conserva_el_oficial():
    utils._CACHE_TEMARIO.clear()
    db = _Db([_Doc2("bloque_01", {"titulo": "B"}, {"temas": [
        _Doc("tema_01", {"titulo": "Enunciado oficial larguísimo. Con muchas partes.", "titulo_corto": "Corto"}),
        _Doc("tema_02", {"titulo": "Solo oficial"}),
    ]})])
    temas = utils.obtener_temas_navegables(db, "Temario X")
    por_id = {t["id"]: t for t in temas}
    assert por_id["bloque_01-tema_01"]["titulo"] == "Corto"
    assert por_id["bloque_01-tema_01"]["titulo_oficial"].startswith("Enunciado oficial")
    assert por_id["bloque_01-tema_02"]["titulo"] == "Solo oficial"


def test_hay_titulo_corto_para_todos_los_temas_y_es_corto():
    todos = tc.todos()
    esperado = {"AUXILIAR": 28, "AGE": 45, "GACE": 58, "GESTION_PROCESAL": 68,
                "TRAMITACION_PROCESAL": 37, "AUXILIO_JUDICIAL": 26}
    assert {k: len(v) for k, v in todos.items()} == esperado
    for opos, titulos in todos.items():
        assert all(0 < len(t) <= 70 for t in titulos.values()), opos
    assert len(set(todos["GESTION_PROCESAL"].values())) == 68  # sin repetidos dentro de una oposición


def test_los_cortos_de_justicia_cubren_los_temas_oficiales():
    assert len(tc.GESTION_PROCESAL) == len(c.PROGRAMA["GESTION"])
    assert len(tc.TRAMITACION_PROCESAL) == len(c.PROGRAMA["TRAMITACION"])
    assert len(tc.AUXILIO_JUDICIAL) == len(c.PROGRAMA["AUXILIO"])
