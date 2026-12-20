import actualizar_fichas_propias as af
from especificaciones_temario import actualizacion_gobierno_abierto_agenda2030 as spec


class _Snap:
    def __init__(self, d): self._d = d; self.exists = d is not None
    def to_dict(self): return self._d
class _Doc:
    def __init__(self, st, k): self.st, self.k = st, k
    def get(self): return _Snap(self.st.get(self.k))
    def update(self, d): self.st[self.k].update(d)
    def set(self, d): self.st[self.k] = d
    def collection(self, n): return _Col(self.st, self.k + "/" + n)
class _Col:
    def __init__(self, st, pref): self.st, self.pref = st, pref
    def document(self, i): return _Doc(self.st, self.pref + "/" + i)
class _DB:
    def __init__(self): self.st = {}
    def collection(self, n): return _Col(self.st, n)


def test_los_textos_no_repiten_los_errores_corregidos():
    t = spec.TEXTO_GA
    assert "V Plan" in t and "Real Decreto 371/2026" in t and "6 de octubre de 2025" in t and "218" in t
    assert "Foro de Gobierno Abierto, regulado por la Orden DSA/819/2020" not in t
    assert "Retos País" in spec.TEXTO_A2030 and "cuatro" in spec.TEXTO_A2030 and "revisada en 2026" in spec.TEXTO_A2030


def test_reemplaza_solo_si_el_texto_actual_es_el_esperado():
    op = {"reemplazar": {"f1": {"titulo": "T", "texto": "nuevo texto", "hash_antes": af.hash_texto("viejo")}}}
    assert af.planificar(op, lambda f: "viejo")[0]["tipo"] == "reemplazar"
    assert af.planificar(op, lambda f: "otro cambiado")[0]["tipo"] == "omitida"
    assert af.planificar(op, lambda f: None)[0]["tipo"] == "omitida"
    assert af.planificar(op, lambda f: "nuevo texto")[0]["tipo"] == "sin_cambio"


def test_aplicar_guarda_copia_y_es_idempotente():
    db = _DB()
    ruta = "Temario X/b/temas/t/subbloques/"
    db.st[ruta + "f1"] = {"titulo": "T", "texto": "viejo"}
    op = {"reemplazar": {"f1": {"titulo": "T", "texto": "nuevo", "hash_antes": af.hash_texto("viejo")}},
          "crear": {"p1": {"titulo": "P", "texto": "propia", "fuente": "Contenido original"}}}
    leer = lambda f: (db.st.get(ruta + f) or {}).get("texto")
    assert af.aplicar_acciones(db, "Temario X", "b", "t", af.planificar(op, leer)) == 2
    assert db.st[ruta + "f1"]["texto"] == "nuevo" and db.st[ruta + "p1"]["texto"] == "propia"
    assert any(k.startswith(af.COL_BACKUP) for k in db.st)
    assert af.aplicar_acciones(db, "Temario X", "b", "t", af.planificar(op, leer)) == 0  # repetir no cambia nada


def test_las_operaciones_apuntan_a_temas_existentes_y_con_hash():
    import oposiciones
    for o in spec.OPERACIONES:
        assert o["op"] in oposiciones.OPOSICIONES
        for r in (o.get("reemplazar") or {}).values():
            assert len(r["hash_antes"]) == 12


def test_carta_de_derechos_oficial_estructura_y_derechos_completos():
    import re
    from especificaciones_temario import actualizacion_carta_derechos as c
    assert len(c.OPERACIONES) == 3 and all(len(o["reemplazar"]) == 6 for o in c.OPERACIONES)
    todos = "\n".join(c.TEXTOS.values())
    assert [int(n) for n in re.findall(r"(?m)^(\d+)\.-", todos)][:41] == list(range(1, 42))  # los 41 derechos, en orden
    assert "representado" in todos and "reresentado" not in todos
