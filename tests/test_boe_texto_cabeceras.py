import boe_texto


def test_quita_la_cabecera_del_pdf_partida_en_varias_lineas():
    t = "fin de frase.NORMATIVA PARA INGRESO EN EL CUERPO DE GESTIÓN DE LA\n\nADMINISTRACIÓN CIVIL DEL ESTADO\n\n§ 60  Estatuto [parcial]\n\n– 2620 –\nsigue el texto."
    limpio = boe_texto.quitar_cabeceras_pdf(t)
    assert "NORMATIVA" not in limpio and "ADMINISTRACIÓN CIVIL" not in limpio and "sigue el texto" in limpio


def test_la_cabecera_en_una_linea_sigue_funcionando():
    t = "frase.NORMATIVA PARA INGRESO EN EL CUERPO DE GESTIÓN DE LA ADMINISTRACIÓN CIVIL DEL ESTADO\n§ 2  Constitución\n– 12 –\nresto"
    assert boe_texto.quitar_cabeceras_pdf(t) == "frase. \nresto".replace(" \n", "\n") or "NORMATIVA" not in boe_texto.quitar_cabeceras_pdf(t)
