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


def test_sustituir_cambia_solo_lo_indicado_y_es_idempotente():
    db = _DB()
    ruta = "Temario X/b/temas/t/subbloques/"
    db.st[ruta + "f1"] = {"titulo": "Título", "texto": "uno A dos A tres B"}
    op = {"sustituir": {"f1": {"cambios": [("A", "Z"), ("B", "Y")]}}}
    leer = lambda f: (db.st.get(ruta + f) or {}).get("texto")
    acc = af.planificar(op, leer)
    assert acc[0]["tipo"] == "reemplazar" and acc[0]["texto"] == "uno Z dos Z tres Y" and acc[0]["titulo"] is None
    assert af.aplicar_acciones(db, "Temario X", "b", "t", acc) == 1
    assert db.st[ruta + "f1"]["texto"] == "uno Z dos Z tres Y" and db.st[ruta + "f1"]["titulo"] == "Título"
    assert any(k.startswith(af.COL_BACKUP) for k in db.st)
    assert af.planificar(op, leer)[0]["tipo"] == "sin_cambio"  # repetir no cambia nada


def test_sustituir_omite_la_ficha_si_falta_el_texto_esperado():
    op = {"sustituir": {"f1": {"cambios": [("no existe", "ZZZ")]}}}
    assert af.planificar(op, lambda f: "otro texto")[0]["tipo"] == "omitida"
    assert af.planificar(op, lambda f: None)[0]["tipo"] == "omitida"


def test_correccion_ofimatica_cambios_coherentes():
    import oposiciones
    from especificaciones_temario import correccion_ofimatica_2026 as c
    for o in c.OPERACIONES:
        assert o["op"] in oposiciones.OPOSICIONES
        for r in (o.get("sustituir") or {}).values():
            for viejo, nuevo in r["cambios"]:
                assert viejo and nuevo and viejo != nuevo and viejo not in nuevo
    # los errores corregidos no pueden volver a aparecer en los textos nuevos
    nuevos = " ".join(n for o in c.OPERACIONES for r in (o.get("sustituir") or {}).values() for _, n in r["cambios"])
    assert "Ctrl + E (o Ctrl + A" not in nuevos and "Autonumérico" not in nuevos and "ha sido eliminada" not in nuevos
    assert "#¡DIV/0!" in nuevos and "Autonumeración" in nuevos


def test_ficha_carta_de_servicios_tiene_los_datos_oficiales():
    from especificaciones_temario import correccion_ofimatica_2026 as c
    t = c.TEXTO_CARTA
    for dato in ("2026-2029", "quince minutos", "5 días hábiles", "060", "Francisco Gervás", "16.4", "art. 67"):
        assert dato in t


def test_recortar_quita_solo_el_tramo_entre_las_marcas_y_es_idempotente():
    op = {"recortar": {"f1": {"desde": "NOTA:", "hasta": "4. Apartado", "max": 100}}}
    actual = "3. Apartado tres.\nNOTA: texto viejo que ya no vale.\n4. Apartado cuatro."
    a = af.planificar(op, lambda f: actual)[0]
    assert a["tipo"] == "reemplazar" and a["texto"] == "3. Apartado tres.\n4. Apartado cuatro." and a["titulo"] is None
    assert af.planificar(op, lambda f: a["texto"])[0]["tipo"] == "sin_cambio"


def test_recortar_no_actua_si_las_marcas_no_son_unicas_o_el_tramo_es_demasiado_largo():
    op = {"recortar": {"f1": {"desde": "NOTA:", "hasta": "4.", "max": 10}}}
    assert af.planificar(op, lambda f: "x NOTA: " + "y" * 50 + " 4. fin")[0]["tipo"] == "omitida"
    assert af.planificar(op, lambda f: "NOTA: NOTA: a 4. fin")[0]["tipo"] == "omitida"
    assert af.planificar(op, lambda f: None)[0]["tipo"] == "omitida"
