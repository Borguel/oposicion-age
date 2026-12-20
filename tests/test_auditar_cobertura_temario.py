import auditar_cobertura_temario as a

XML = """<?xml version="1.0" encoding="utf-8"?><response><data><texto>
<bloque id="a1" tipo="precepto" titulo="Artículo 1"><version id_norma="X"><p class="articulo">Artículo 1. Objeto.</p>
<p class="parrafo">Esta ley regula el procedimiento administrativo común de las administraciones públicas del Estado.</p>
<blockquote><p class="cita_con_pleca">Redacción anterior:</p><p class="parrafo">"Texto antiguo que ya no rige en absoluto."</p></blockquote>
<blockquote><p class="nota_pie">Se modifica por el art. 1 de la Ley 1/2020. Ref. BOE-A-2020-1</p></blockquote></version></bloque>
<bloque id="a2" tipo="precepto" titulo="Artículo cuarto bis"><version id_norma="X"><p class="articulo">Artículo cuarto bis.</p><p class="parrafo">Los jueces aplicarán el Derecho de la Unión Europea con arreglo a la jurisprudencia.</p></version></bloque>
<bloque id="a3" tipo="precepto" titulo="Artículo 3"><version id_norma="X"><p class="articulo">Artículo 3. (Derogado)</p></version></bloque>
<bloque id="da" tipo="precepto" titulo="Disposición adicional primera"><version id_norma="X"><p class="parrafo">Disposición adicional primera. Las referencias se entenderán hechas a la norma vigente en cada momento.</p></version></bloque>
</texto></data></response>"""


def test_preceptos_boe_salta_notas_y_redaccion_anterior():
    p = a.preceptos_boe(XML)
    assert set(p) == {"art:1", "art:4 bis", "art:3", "disp:disposicion adicional primera"}
    assert "Texto antiguo" not in p["art:1"]["texto"] and "Ref. BOE" not in p["art:1"]["texto"]
    assert p["art:3"]["derogado"] and not p["art:1"]["derogado"]


def test_etiquetas():
    assert a.etiqueta_articulo("17 bis") == "17 bis" and a.etiqueta_articulo("cuarto bis") == "4 bis"
    assert a.etiqueta_articulo("primero") == "1" and a.etiqueta_articulo("ciento veintidós") == "122"


def test_preceptos_guardados_parte_por_cabeceras():
    ficha = {"texto": "Artículo 1. Objeto.\nEsta ley regula el procedimiento administrativo común de las administraciones públicas del Estado.\n\n"
                      "Artículo 4 bis.\nLos jueces aplicarán el Derecho de la Unión Europea con arreglo a la jurisprudencia."}
    g = a.preceptos_guardados([ficha])
    assert set(g) == {"art:1", "art:4 bis"}


def test_comparar_por_contencion_presentes_alterados_ausentes_y_extra():
    boe = a.preceptos_boe(XML)
    guardado = ("Artículo 1. Objeto.\nEsta ley regula el procedimiento administrativo común de las administraciones públicas del Estado.\n"
                "Artículo 4 bis.\nLos jueces aplicarán el Derecho nacional con arreglo a otra cosa totalmente distinta aquí.\n"
                "Artículo 9. Algo que ya no existe en la norma vigente y que sobra completamente en lo guardado de la ley.")
    r = a.comparar_norma(guardado, boe, {"art:1", "art:4 bis", "art:9"})
    assert r["presentes"] == 1 and [d["precepto"] for d in r["alterados"]] == ["art:4 bis"]
    assert r["ausentes"] == "disp. disposicion adicional primera" and r["n_ausentes"] == 1
    assert r["extra_pct"] > 3 and r["extra_ejemplo"]


def test_texto_para_comparar_quita_notas_en_linea_y_cabeceras():
    ficha = {"texto": "Artículo 1. Objeto de la ley que se pregunta aquí.\nSe modifica por el art. 3 de la Ley 1/2020, de 3 de mayo. Ref. BOE-A-2020-1 Siga el texto.\n"
                      "NORMATIVA PARA INGRESO EN EL CUERPO DE GESTIÓN DE LA ADMINISTRACIÓN CIVIL DEL ESTADO\n§ 5 Ley X\n– 12 –\nVéase el artículo 3. Ref. BOE-A-2020-2\nOtra línea normal."}
    t = a.texto_para_comparar([ficha])
    assert "Ref. BOE" not in t and "NORMATIVA PARA" not in t and "– 12 –" not in t and "Otra línea normal" in t


def test_comprimir():
    assert a.comprimir({"art:1", "art:2", "art:3", "art:7", "art:7 bis"}) == "1-3, 7, 7 bis"


def test_higiene():
    assert a.higiene_ficha({"texto": ""}) == ["vacía"]
    assert any("corta" in x for x in a.higiene_ficha({"texto": "Artículo 1. Poco."}))
    assert any("codificación" in x for x in a.higiene_ficha({"texto": "Ã©" * 100}))
    assert any("formato manual" in x for x in a.higiene_ficha({"texto": "Título provisional " + "x " * 100}))
    assert any("nota" in x for x in a.higiene_ficha({"texto": "Artículo 1. " + "texto largo " * 20 + "\nSe modifica por el art. 1 de la Ley 1/2020. Ref. BOE-A-2020-1"}))
    assert not any("nota" in x for x in a.higiene_ficha({"texto": "Artículo 1. " + "texto largo " * 20 + "\nSe modifica por el art. 1 de la Ley 1/2020. Ref. BOE-A-2020-1"}, revisar_notas=False))


def test_agrupar_y_resolver():
    tema = {"fichas": [{"id": "1", "titulo": "Ley 39/2015, de 1 de octubre, del Procedimiento Administrativo Común.", "texto": "x"},
                       {"id": "2", "titulo": "Epígrafe 1", "texto": "y"}]}
    normas, propias = a.agrupar_normas(tema)
    assert list(normas) == ["Ley 39/2015, de 1 de octubre, del Procedimiento Administrativo Común"] and len(propias) == 1
    buscar = lambda n: [{"identificador": "BOE-A-X", "titulo": "Ley 39/2015, de 1 de octubre, del Procedimiento Administrativo Común."}]
    assert a.resolver_boe_id("Ley 39/2015, de 1 de octubre, del Procedimiento Administrativo Común", buscar) == "BOE-A-X"
    assert a.resolver_boe_id("Constitución Española") == "BOE-A-1978-31229"
    assert a.resolver_boe_id("Reglamento (UE) 2016/679 del Parlamento") is None


def test_auditar_extremo_a_extremo_con_red_simulada():
    tema = {"op": "X", "bloque": "b1", "tema": "t1", "titulo": "Tema", "fichas": [
        {"id": "f1", "titulo": "Ley 39/2015, de 1 de octubre, del Procedimiento Administrativo Común.",
         "texto": "Artículo 1. Objeto.\nEsta ley regula el procedimiento administrativo común de las administraciones públicas del Estado.\n"}]}
    buscar = lambda n: [{"identificador": "BOE-A-X", "titulo": "Ley 39/2015, de 1 de octubre, del Procedimiento Administrativo Común."}]
    res = a.auditar([tema], descargar_xml=lambda i: XML, buscar=buscar)
    n = res["temas"][0]["normas"][0]
    assert n["boe_id"] == "BOE-A-X" and n["presentes"] == 1 and res["resumen"]["normas_resueltas"] == 1
    assert "# Auditoría" in a.informe_markdown(res)


def test_elige_la_version_vigente_aunque_el_boe_no_las_de_ordenadas():
    xml = """<response><data><texto><bloque id="a1" tipo="precepto" titulo="Artículo 1">
    <version fecha_publicacion="20150729" fecha_vigencia="20150818"><p>Artículo 1. Los progenitores que pretendan algo concreto aquí.</p></version>
    <version fecha_publicacion="20150722" fecha_vigencia="20151001"><p>Artículo 1. Los padres que pretendan algo concreto aquí mismo.</p></version>
    <version fecha_publicacion="20300101" fecha_vigencia="20300102"><p>Artículo 1. Texto futuro que aún no rige para nadie.</p></version>
    </bloque></texto></data></response>"""
    assert "progenitores" in a.preceptos_boe(xml, hoy="20261220")["art:1"]["texto"]  # la última publicada que ya rige
    assert "futuro" in a.preceptos_boe(xml, hoy="20310101")["art:1"]["texto"]


def test_una_version_con_vigencia_posterior_pero_publicada_antes_no_gana():
    # caso real (RDLeg 8/2015 art. 279): la versión de 2023 con vigencia 1-6-2024 quedó sin efecto por normas publicadas después
    xml = """<response><data><texto><bloque id="a1" tipo="precepto" titulo="Artículo 279">
    <version fecha_publicacion="20231220" fecha_vigencia="20240601"><p>Artículo 279. Versión breve de 2023 que no llegó a regir.</p></version>
    <version fecha_publicacion="20240522" fecha_vigencia="20240523"><p>Artículo 279. Versión vigente de mayo de 2024 con el texto completo.</p></version>
    </bloque></texto></data></response>"""
    assert "vigente de mayo" in a.preceptos_boe(xml, hoy="20261220")["art:279"]["texto"]


def test_normas_antiguas_con_titulo_art_n():
    xml = """<response><data><texto><bloque id="a1" tipo="precepto" titulo="Art 1"><version fecha_publicacion="19890101" fecha_vigencia="19890102"><p>Art. 1. Concepto de los anticipos de caja fija en la administración.</p></version></bloque></texto></data></response>"""
    assert set(a.preceptos_boe(xml, hoy="20261220")) == {"art:1"}
    g = a.preceptos_guardados([{"texto": "Art. 1. Concepto de los anticipos de caja fija en la administración.\nArt. 2. Otro artículo distinto del anterior."}])
    assert set(g) == {"art:1", "art:2"}


def test_alias_de_normas_sin_numero_en_el_titulo():
    assert a.es_titulo_de_norma("Resolución de 24 de febrero de 1982 por la que se ordena la publicación del Reglamento del Congreso")
    assert a.resolver_boe_id("Resolución de 24 de febrero de 1982 por la que se ordena la publicación del Reglamento del Congreso") == "BOE-A-1982-5196"
    assert a.resolver_boe_id("Texto refundido del Reglamento del Senado aprobado por la Mesa") == "BOE-A-1994-10830"
    assert a.resolver_boe_id("Resolución de 13 de mayo de 2019, de la Dirección General de Trabajo") == "BOE-A-2019-7414"


def test_el_guion_blando_no_parte_las_palabras():
    assert a.palabras("artícu\u00adlo 13 de la Ley") == a.palabras("artículo 13 de la Ley")
    xml = ('<texto><bloque id="a1" tipo="precepto" titulo="Artículo 1"><version fecha_vigencia="20200101">'
           '<p class="articulo">Artículo 1. Objeto</p><p>El presente artícu\u00adlo regula los plazos aplicables a todos los procedimientos.</p></version></bloque></texto>')
    assert "\u00ad" not in a.preceptos_boe(xml)["art:1"]["texto"]


def test_una_version_pendiente_sin_fecha_de_vigencia_no_es_el_texto_aplicable():
    # caso real (Reglamento del Congreso art. 23): la reforma de julio de 2026 entra en vigor en la XVI legislatura
    xml = """<response><data><texto><bloque id="a1" tipo="precepto" titulo="Art 23">
    <version fecha_publicacion="20250731" fecha_vigencia="20250731"><p>Artículo 23. Texto vigente con el quince por ciento de los votos.</p></version>
    <version fecha_publicacion="20260728" fecha_vigencia=""><blockquote><p>Téngase en cuenta que esta actualización entra en vigor en la XVI legislatura, según determina su disposición final.</p></blockquote><p>Artículo 23. Texto nuevo con el diez por ciento de los votos.</p></version>
    </bloque></texto></data></response>"""
    assert "quince por ciento" in a.preceptos_boe(xml, hoy="20261220")["art:23"]["texto"]


def test_las_notas_del_boe_y_los_textos_citados_no_cuentan_como_alteracion():
    boe = {"art:62": {"titulo": "Artículo 62", "derogado": False,
                      "texto": "Artículo 62. Plazo.\nLas entidades presentarán la cuenta justificativa ante el órgano concedente dentro del plazo fijado.\n(*) La referencia debe entenderse hecha al apartado 4 del art. 20."},
           "art:20": {"titulo": "Artículo 20", "derogado": False,
                      "texto": "Artículo 20. Reforma.\nUno. Se modifica el artículo 14 que queda redactado como sigue:\nDos. Se modifica el artículo 266 que queda redactado como sigue:"}}
    guardado = ("Artículo 62. Plazo.\nLas entidades presentarán la cuenta justificativa ante el órgano concedente dentro del plazo fijado.\n\n"
                "Artículo 20. Reforma.\nUno. Se modifica el artículo 14 que queda redactado como sigue:\n« Artículo 14. Texto citado de la reforma por completo. »\n"
                "Dos. Se modifica el artículo 266 que queda redactado como sigue:\n« Artículo 266. Otro texto citado. »")
    r = a.comparar_norma(guardado, boe, None)
    assert not r["alterados"], r["alterados"]


def test_una_cabecera_sin_cuerpo_no_es_un_precepto_guardado():
    fichas = [{"texto": "Disposición adicional primera.\nDisposición adicional segunda.\nDisposición adicional tercera.\n"
                        "Artículo 5. Objeto.\nEste artículo tiene cuerpo suficiente para considerarse guardado en la ficha."}]
    g = a.preceptos_guardados(fichas)
    assert "art:5" in g and not any(k.startswith("disp:") for k in g)
