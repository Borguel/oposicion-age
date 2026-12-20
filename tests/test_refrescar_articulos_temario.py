import auditar_cobertura_temario as aud
import refrescar_articulos_temario as r

XML = """<response><data><texto>
<bloque id="a1" tipo="precepto" titulo="Artículo 1"><version fecha_publicacion="20200101" fecha_vigencia="20200102"><p>Artículo 1. Objeto de la ley.</p><p>Esta ley regula el procedimiento administrativo común de las administraciones públicas del Estado español.</p></version></bloque>
<bloque id="a2" tipo="precepto" titulo="Artículo 2"><version fecha_publicacion="20200101" fecha_vigencia="20200102"><p>Artículo 2. Ámbito.</p><p>Los progenitores que pretendan algo concreto comparecerán ante el tribunal competente del expediente.</p></version></bloque>
<bloque id="a3" tipo="precepto" titulo="Artículo 3"><version fecha_publicacion="20200101" fecha_vigencia="20200102"><p>Artículo 3. Plazo.</p><p>El plazo para recurrir será de un mes contado desde el día siguiente a la notificación del acto.</p></version></bloque>
</texto></data></response>"""

TITULO = "Ley 39/2015, de 1 de octubre, del Procedimiento Administrativo Común"
BUSCAR = lambda n: [{"identificador": "BOE-A-X", "titulo": TITULO + "."}]


def _tema():
    f1 = ("Artículo 1. Objeto de la ley.\nEsta ley regula el procedimiento administrativo común de las administraciones públicas del Estado español.\n\n"
          "Artículo 2. Ámbito.\nLos padres que pretendan algo concreto comparecerán ante el tribunal competente del expediente.\n\n"
          "Artículo 3. Plazo.\nEl plazo para recurrir será de un mes contado desde el día siguiente a la notificación del acto.\n")
    return {"op": "AGE", "bloque": "bloque_01", "tema": "tema_01", "titulo": "t", "fichas": [{"id": "sub_div_001", "titulo": TITULO, "texto": f1}]}


def test_planifica_solo_el_articulo_desactualizado():
    acciones, manuales = r.planificar([_tema()], descargar_xml=lambda i: XML, buscar=BUSCAR)
    assert [a["precepto"] for a in acciones] == ["art:2"] and not manuales
    a = acciones[0]
    assert "progenitores" in a["_nuevo"] and "Artículo 3" not in a["_nuevo"]


class _Snap:
    def __init__(self, d): self._d = d; self.exists = d is not None
    def to_dict(self): return self._d
class _Ref:
    def __init__(self, st, k): self.st, self.k = st, k
    def get(self): return _Snap(self.st.get(self.k))
    def update(self, d): self.st[self.k].update(d)
    def set(self, d): self.st[self.k] = d
class _Col:
    def __init__(self, st, pref): self.st, self.pref = st, pref
    def document(self, i): return _Doc(self.st, self.pref + [i])
class _Doc(_Ref):
    def __init__(self, st, ruta): super().__init__(st, "/".join(ruta)); self.ruta = ruta
    def collection(self, n): return _Col(self.st, self.ruta + [n])
class _DB:
    def __init__(self): self.st = {}
    def collection(self, n): return _Col(self.st, [n])


def test_aplica_con_copia_y_respeta_cambios_posteriores():
    t = _tema()
    acciones, _ = r.planificar([t], descargar_xml=lambda i: XML, buscar=BUSCAR)
    db = _DB()
    ruta = "Temario AGE/bloque_01/temas/tema_01/subbloques/sub_div_001"
    db.st[ruta] = {"titulo": TITULO, "texto": t["fichas"][0]["texto"]}
    hechas, omitidas = r.aplicar_acciones(db, acciones)
    assert hechas == 1 and not omitidas
    assert "progenitores" in db.st[ruta]["texto"] and "padres que pretendan" not in db.st[ruta]["texto"]
    assert "Artículo 3. Plazo." in db.st[ruta]["texto"]  # el resto de la ficha no cambia
    assert any(k.startswith(r.COL_BACKUP) for k in db.st)
    # si el texto cambió desde la vista previa, no se toca
    db.st[ruta]["texto"] = "otro texto distinto " + db.st[ruta]["texto"]
    hechas, omitidas = r.aplicar_acciones(db, acciones)
    assert hechas == 0 and len(omitidas) == 1


def test_inclusion_parcial_y_ley_modificativa_van_a_manual():
    t = _tema()
    t["fichas"][0]["titulo"] = TITULO + " [Inclusión parcial]"
    acciones, manuales = r.planificar([t], descargar_xml=lambda i: XML, buscar=lambda n: [{"identificador": "BOE-A-X", "titulo": TITULO + " [Inclusión parcial]"}])
    assert not acciones and manuales and "parcial" in manuales[0]["motivo"]
    mod = XML.replace("Esta ley regula", "El artículo 3 queda redactado como sigue: Esta ley regula").replace("Los progenitores", "El apartado queda redactado como sigue: Los progenitores").replace("El plazo para", "El artículo queda redactado en los siguientes términos: El plazo para")
    a2, m2 = r.planificar([_tema()], descargar_xml=lambda i: mod, buscar=BUSCAR)
    assert not a2 and m2 and "modificativo" in m2[0]["motivo"]


def test_segmentos_no_confunde_citas_con_cabeceras():
    texto = "Artículo 5. Título.\nTexto del artículo.\nartículo 26.1 de la Ley Orgánica 2/2012, de 27 de abril.\nMás texto.\n\nArtículo 6. Otro.\nTexto."
    claves = [k for _, _, k in r.segmentos(texto)]
    assert claves == ["art:5", "art:6"]


def test_articulo_reescrito_por_una_reforma_se_sustituye_si_conserva_numero_y_titulo():
    xml = XML.replace("Esta ley regula el procedimiento administrativo común de las administraciones públicas del Estado español.",
                      "Los poderes públicos impulsarán medidas efectivas y pertinentes para lograr la máxima autonomía personal e inclusión plena.")
    t = _tema()
    t["fichas"][0]["texto"] = t["fichas"][0]["texto"].replace(
        "Esta ley regula el procedimiento administrativo común de las administraciones públicas del Estado español.",
        "Este proceso se inicia con la detección de deficiencias y continuará hasta la consecución del máximo desarrollo.")
    acciones, manuales = r.planificar([t], descargar_xml=lambda i: xml, buscar=BUSCAR)
    assert "art:1" in [a["precepto"] for a in acciones]
    # mismo cuerpo distinto Y título distinto: sigue a mano
    t["fichas"][0]["texto"] = t["fichas"][0]["texto"].replace("Artículo 1. Objeto de la ley.", "Artículo 1. Cosa totalmente diferente xyz.")
    acciones, manuales = r.planificar([t], descargar_xml=lambda i: xml, buscar=BUSCAR)
    assert "art:1" not in [a["precepto"] for a in acciones]
