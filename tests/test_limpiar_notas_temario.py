import limpiar_notas_temario as ln

NOTA = "Se modifica el apartado 2 por el art. 128.1 del Real Decreto-ley 6/2023, de 19 de diciembre. Ref. BOE-A-2023-25758#a1-40"
TEXTO = ("Artículo 5. Los plazos señalados por días se contarán a partir del día siguiente a la notificación del acto, "
         "excluyéndose del cómputo los sábados, los domingos y los declarados festivos.\n" + NOTA + "\nTéngase en cuenta lo dispuesto.")


class _Ref:
    def __init__(self, store, clave): self.store, self.clave = store, clave
    def update(self, d): self.store[self.clave].update(d)
    def set(self, d): self.store[self.clave] = d
class _Doc:
    def __init__(self, ref, datos, id_): self.reference, self._d, self.id = ref, datos, id_
    def to_dict(self): return self._d


def test_analiza_y_quita_solo_las_notas():
    limpio, quitadas = ln.analizar_texto(TEXTO)
    assert "Ref. BOE" not in limpio and "Téngase" not in limpio and limpio.startswith("Artículo 5.") and "sábados" in limpio
    assert len(quitadas) == 2


def test_texto_sin_notas_no_cambia():
    limpio, quitadas = ln.analizar_texto("Artículo 1. Texto normal.")
    assert quitadas == [] and limpio == "Artículo 1. Texto normal."


def test_guarda_de_seguridad():
    assert ln.es_seguro(TEXTO, ln.analizar_texto(TEXTO)[0])
    assert not ln.es_seguro(NOTA * 3, "")
    assert not ln.es_seguro("a" * 100, "a" * 10)


def test_procesar_preview_no_escribe_y_aplicar_hace_copia(monkeypatch):
    store = {"f1": {"titulo": "t", "texto": TEXTO}, "f2": {"titulo": "u", "texto": "Artículo 2. Sin notas en esta ficha de ejemplo."},
             "f3": {"titulo": "v", "texto": NOTA}}
    copias = {}
    fichas = [("b", "t", _Doc(_Ref(store, k), dict(v), k)) for k, v in store.items()]
    monkeypatch.setattr(ln, "recorrer", lambda db, col: [(b, t, d.reference, d.id, d.to_dict()) for b, t, d in fichas])

    class DB:
        def collection(self, _n):
            outer = self
            class C:
                def document(self, i):
                    class D:
                        def set(_s, datos): copias[i] = datos
                    return D()
            return C()
    informe = ln.procesar(DB(), "Temario X", aplicar=False)
    assert informe["fichas"] == 3 and informe["afectadas"] == 1 and len(informe["omitidas_por_seguridad"]) == 1
    assert "Ref. BOE" in store["f1"]["texto"] and not copias
    ln.procesar(DB(), "Temario X", aplicar=True)
    assert "Ref. BOE" not in store["f1"]["texto"] and len(copias) == 1
    assert store["f3"]["texto"] == NOTA  # la ficha que quedaría vacía no se toca


def test_conserva_notas_con_efecto_pendiente():
    pendiente = "Se modifica el apartado 1 por el art. 2 de la Ley Orgánica 2/2024, de 1 de agosto. Ref. BOE-A-2024-15936 Téngase en cuenta que esta modificación no será de aplicación hasta que se apruebe el desarrollo."
    texto = "Artículo 7. Los plazos se cuentan por días hábiles salvo disposición en contrario.\n" + pendiente + "\n" + NOTA
    limpio, quitadas = ln.analizar_texto(texto)
    assert pendiente in limpio and NOTA not in limpio and len(quitadas) == 1
    assert ln.notas_conservadas(texto) == [pendiente]
    # el comportamiento por defecto (generador, Las Rozas) no cambia: quita ambas
    import boe_texto
    assert "no será de aplicación" not in boe_texto.quitar_notas_consolidadas(texto)


def test_nota_con_fecha_ya_pasada_se_limpia_y_con_fecha_futura_se_conserva():
    import datetime
    import boe_texto
    hoy = datetime.date(2026, 12, 21)
    vencida = ('Téngase en cuenta de esta actualización de los apartados 2 y 3, establecida por el art. 1.1 del Real Decreto-ley 11/2024, de 23 de diciembre. '
               'Ref. BOE-A-2024-26917, entra en vigor el 1 de abril de 2025, según determina su disposición final 3. Redacción anterior: "2. Cuando se acceda a la pensión, '
               'hasta que se cumpla el plazo, se reconocerá un complemento."')
    futura = ("Téngase en cuenta que esta actualización, establecida por la disposición final 1 del Real Decreto 707/2026, de 2 de septiembre, "
              "Ref. BOE-A-2026-18509#df, entra en vigor el 2 de enero de 2027, según determina su disposición final 8. Redacción anterior: \"")
    sin_fecha = ("Téngase en cuenta que esta actualización, establecida por el art. único de la Reforma del Reglamento de 23 de julio de 2026. "
                 "Ref. BOE-A-2026-16353, entra en vigor en la XVI legislatura, según determina su disposición final.")
    assert not boe_texto.efecto_pendiente(vencida, hoy)   # el «hasta que» está solo dentro de la redacción anterior y la fecha ya pasó
    assert boe_texto.efecto_pendiente(futura, hoy)
    assert boe_texto.efecto_pendiente(sin_fecha, hoy)
    assert boe_texto.es_nota_consolidada(vencida, conservar_efecto_pendiente=True)
    assert not boe_texto.es_nota_consolidada(futura, conservar_efecto_pendiente=True) or datetime.date.today() >= datetime.date(2027, 1, 2)
    assert not boe_texto.es_nota_consolidada(sin_fecha, conservar_efecto_pendiente=True)
