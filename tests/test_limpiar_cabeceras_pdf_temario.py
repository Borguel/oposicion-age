import limpiar_cabeceras_pdf_temario as lc

CAB = "NORMATIVA PARA INGRESO EN EL CUERPO DE GESTIÓN DE LA ADMINISTRACIÓN CIVIL DEL ESTADO\n§ 2  Constitución Española\n– 12 –\n"
TEXTO = ("Artículo 15. Todos tienen derecho a la vida y a la integridad física y moral, sin que, en ningún caso, puedan ser sometidos a tortura. "
         "Queda abolida " + CAB + "la pena de muerte, salvo lo que puedan disponer las leyes penales militares para tiempos de guerra.\n")


def test_quita_cabecera_en_mitad_de_frase():
    limpio, n = lc.analizar_texto(TEXTO)
    assert n == 3 and "NORMATIVA PARA" not in limpio and "§ 2" not in limpio and "– 12 –" not in limpio
    assert "Queda abolida" in limpio and "la pena de muerte" in limpio


def test_sin_cabeceras_no_cambia_ni_la_separacion_de_parrafos():
    t = "Artículo 1. Uno.\n\n\n\nArtículo 2. Dos."
    assert lc.analizar_texto(t) == (t, 0)


def test_guarda_de_seguridad():
    largo = "Texto normal de un artículo largo. " * 40 + CAB + "Y sigue el texto del artículo.\n"
    assert lc.es_seguro(largo, lc.analizar_texto(largo)[0])
    assert not lc.es_seguro(CAB * 5, "")
