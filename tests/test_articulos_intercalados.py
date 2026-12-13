from generador_preguntas_verificado import _extraer_articulos


def test_los_articulos_con_sufijo_latino_son_fragmentos_propios():
    texto = ("Artículo 366. Primero.\nArtículo 367. Segundo.\nArtículo 367 quáter. Tercero.\n"
             "Artículo 367 sexies. Cuarto.\nArtículo 368 bis. Quinto.")
    frags = _extraer_articulos(texto)
    assert len(frags) == 5
    assert [f["texto"].split(".")[1].strip() for f in frags] == ["Primero", "Segundo", "Tercero", "Cuarto", "Quinto"]
