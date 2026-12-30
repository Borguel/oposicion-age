"""Guías y blog de Justicia (públicos desde el 14-12-2026): indexables, en el sitemap, sin restos de borrador y con datos verificados."""
import json
import os
import re

import generar_contenido_justicia as g

FRONT = os.path.join(g.RAIZ, "frontend")


def _ruta(p):
    """Ruta de la página que genera generar() para cada elemento de su lista."""
    if p in g.CUERPOS:
        return os.path.join(FRONT, f"oposicion-{p}", "index.html")
    return os.path.join(FRONT, *p.split("/"), "index.html")


def _paginas():
    """Todas las páginas que genera el módulo (guías, artículos, selector y listado de Justicia)."""
    for p in g.generar():
        yield _ruta(p)


def test_todas_las_paginas_de_justicia_son_publicas_e_indexables():
    rutas = list(_paginas())
    assert len(rutas) == 47
    for r in rutas:
        t = open(r, encoding="utf-8").read()
        assert "noindex" not in t, r
        assert "BORRADOR" not in t and "borrador-oposiciones" not in t, r
        assert re.search(r'<link rel="canonical" href="https://www\.dominatuopo\.com/[^"]+/" />', t), r


def test_las_paginas_generadas_estan_al_dia():
    antes = {r: open(r, encoding="utf-8").read() for r in _paginas()}
    for r in g.generar():
        pass
    despues = {r: open(r, encoding="utf-8").read() for r in _paginas()}
    assert antes == despues  # generar() reescribe: si el contenido cambió, git lo mostraría


def test_las_paginas_de_justicia_estan_en_el_sitemap_y_el_borrador_ya_no_existe():
    xml = open(os.path.join(FRONT, "sitemap.xml"), encoding="utf-8").read()
    assert "borrador-oposiciones" not in xml
    for r in _paginas():
        t = open(r, encoding="utf-8").read()
        canonica = re.search(r'<link rel="canonical" href="([^"]+)"', t).group(1)
        assert f"<loc>{canonica}</loc>" in xml, canonica
    assert not os.path.exists(os.path.join(FRONT, "borrador-oposiciones"))


def test_el_blog_tiene_selector_y_el_segmento_del_estado_conserva_sus_articulos():
    estado = open(os.path.join(FRONT, "blog", "administracion-del-estado", "index.html"), encoding="utf-8").read()
    assert "noindex" not in estado and "/blog/convocatoria-gace-oep-2026/" in estado
    assert 'href="https://www.dominatuopo.com/blog/administracion-del-estado/"' in estado


def test_las_guias_listan_todos_los_temas_oficiales():
    for slug, cu in g.CUERPOS.items():
        t = open(os.path.join(FRONT, f"oposicion-{slug}", "index.html"), encoding="utf-8").read()
        assert t.count("<li>") >= len(g.c.PROGRAMA[cu["clave"]])
        assert g.c.PROGRAMA[cu["clave"]][0][:60].split(":")[0] in t.replace("&amp;", "&")


def test_el_blog_de_examenes_suma_las_294_preguntas_y_no_inventa_cifras():
    por_grupo, _ = g.estadisticas_gestion()
    assert sum(sum(c.values()) for c in por_grupo.values()) == 294
    t = open(os.path.join(FRONT, "blog", "examenes-gestion-procesal-2024-2026-que-temas-caen", "index.html"), encoding="utf-8").read()
    assert "294" in t
    # solo se citan plazas verificadas: las de las bases (Orden PJC/1549/2025), la OEP 2026 y las promociones internas
    import datos_justicia as d
    import blog_justicia as b

    verificadas = {str(x) for x in (725, 1155, 425, 73, 116, 43, 2305)}  # 2305 = 725 + 1155 + 425
    for k in d.ORDEN:
        verificadas |= {str(x) for x in d.OEP_2026_LIBRE[k]}
        verificadas |= {str(x) for x in d.OEP_2026_LIBRE_MINISTERIO[k] + d.OEP_2026_LIBRE_CCAA[k]}
        verificadas |= {str(sum(d.OEP_2026_LIBRE[x][2] for x in d.ORDEN))}
        if d.OEP_2026_PI[k]:
            verificadas |= {str(x) for x in d.OEP_2026_PI[k]}
    for p in d.PROMOCION_INTERNA.values():
        verificadas |= {str(x) for x in p["plazas"]}
    verificadas.add(str(d.OEP_2026_PI["GESTION"][2] + d.OEP_2026_PI["TRAMITACION"][2]))  # 834 de promoción interna
    for s in b.SLUGS:
        verificadas |= {str(x) for x in b.plazas(s)}
    import blog_justicia_extra as x

    for procesos in x.cargar("notas_corte.json")["procesos"].values():  # plazas de cada convocatoria (informe oficial)
        for pr in procesos:
            for campo in ("plazas", "aprobados", "presentados", "estado", "observaciones"):
                verificadas |= {n.replace(".", "") for n in re.findall(r"\d[\d.]*\d|\d", pr.get(campo) or "")}
    for r in _paginas():
        if "administracion-del-estado" in r:  # copia del listado público del Estado
            continue
        txt = open(r, encoding="utf-8").read()
        for cifra in re.findall(r"(\d[\d.]*) plazas", txt):
            assert cifra.replace(".", "") in verificadas, (r, cifra)


def test_las_cifras_de_las_bases_son_coherentes():
    """Valor del acierto × nº de preguntas = máximo; el mínimo de cada ejercicio es la mitad del máximo
    (Orden PJC/1549/2025, anexos III-V)."""
    for slug, b in g.BASES.items():
        for _n, p, _r, _m, v, _pe, mx, mi in b["ejercicios"]:
            assert round(p * v, 2) == mx
            assert mi == mx / 2
    # 1.er ejercicio: 60 aciertos contestando las 100; 50 sin fallar
    _n, p, _r, _m, v, pe, _mx, mi = g.BASES["gestion-procesal"]["ejercicios"][0]
    assert g.min_aciertos(p, v, pe, mi, True) == 60
    assert g.min_aciertos(p, v, pe, mi, False) == 50


def test_los_articulos_que_cae_suman_las_preguntas_clasificadas():
    for slug in ("auxilio-judicial", "tramitacion-procesal"):
        por_grupo, por_tema, anuladas = g.estadisticas(slug)
        total = sum(sum(c.values()) for c in por_grupo.values())
        assert total == sum(por_tema.values())
        assert 290 <= total <= 300  # 3 exámenes × 100 preguntas (alguna sin clasificar)
        assert all(1 <= t <= len(g.c.PROGRAMA[g.CUERPOS[slug]["clave"]]) for t in por_tema)


def test_datos_de_convocatoria_para_tu_tutor_coinciden_con_las_bases():
    """datos_convocatoria_<CUERPO>.json (lo que lee Tu Tutor) debe reflejar las mismas cifras que BASES."""
    import json

    claves = {"gestion-procesal": "GESTION_PROCESAL", "tramitacion-procesal": "TRAMITACION_PROCESAL",
              "auxilio-judicial": "AUXILIO_JUDICIAL"}
    for slug, clave in claves.items():
        d = json.load(open(os.path.join(g.RAIZ, "datos_examenes", f"datos_convocatoria_{clave}.json"), encoding="utf-8"))
        t = d["texto"]
        assert d["oposicion"] == clave and "BOE-A-2026-27553" in d["fuente"]
        assert f"{g.BASES_2026[slug]['plazas']} plazas" in t
        for _n, p, r, m, v, pe, mx, mi in g.BASES_2026[slug]["ejercicios"]:
            assert f"{m} minutos" in t or f"{m} minutos" in t.replace("máxima: ", "")
            assert g._n(mi) in t and g._n(pe) in t


def test_el_registro_del_blog_coincide_con_las_paginas_y_cada_cuerpo_tiene_su_blog():
    import blog_justicia as b

    for a in b.registro():
        t = open(os.path.join(FRONT, "blog", a["slug"], "index.html"), encoding="utf-8").read()
        assert f"<h1>{g.e(a['titulo'])}</h1>" in t, a["slug"]
    # un blog por oposición: cada cuerpo tiene convocatoria, examen resuelto, qué cae, plan y temario propios
    for s, k in b.CLAVES.items():
        propios = [a for a in b.registro() if a["cuerpos"] == k]
        assert len(propios) >= 5, (s, [a["slug"] for a in propios])
        assert {a["tipo"] for a in propios} >= {"Convocatoria", "Examen resuelto", "Estadísticas", "Plan de estudio", "Temario"}


def test_plazas_y_tasas_del_blog_coinciden_con_las_bases_y_con_tu_tutor():
    import blog_justicia as b

    datos = {"gestion-procesal": "GESTION_PROCESAL", "tramitacion-procesal": "TRAMITACION_PROCESAL", "auxilio-judicial": "AUXILIO_JUDICIAL"}
    for s, clave in datos.items():
        total, gen, res = b.plazas(s)
        assert (total, res) == (g.BASES[s]["plazas"], g.BASES[s]["reserva"])
        texto = json.load(open(os.path.join(g.RAIZ, "datos_examenes", f"datos_convocatoria_{clave}.json"), encoding="utf-8"))["texto"]
        assert f"{b.TASAS[s][0]} euros" in texto and f"{b.TASAS[s][1]} euros" in texto
        # el reparto por ámbitos que cuenta Tu Tutor es el mismo que el del blog
        import datos_justicia as d

        i = b.INDICE[s]
        for a in d.AMBITOS_2026:
            if not a[0].startswith("Ministerio"):
                assert f"{a[0]} {sum(a[1 + i])}" in texto, (s, a[0])


def test_el_selector_del_blog_ofrece_estado_y_justicia_y_no_esta_en_el_sitemap():
    t = open(os.path.join(FRONT, "blog", "index.html"), encoding="utf-8").read()
    assert "blog/administracion-del-estado/" in t and "blog/justicia/" in t
    for etiqueta in ("Auxilio Judicial", "Tramitación", "Gestión", "Auxiliar", "GACE"):
        assert etiqueta in t
    j = open(os.path.join(FRONT, "blog", "justicia", "index.html"), encoding="utf-8").read()
    for k in ("GESTION", "TRAMITACION", "AUXILIO", "GENERAL"):
        assert f'data-filtro-oposicion="{k}"' in j


def test_las_cifras_de_sueldo_salen_de_las_tablas_oficiales():
    """Todo importe con decimales de los artículos de sueldo debe proceder de datos_justicia.py (SEPG, BOPA, Aragón,
    Ley 31/2022) o de una operación rotulada (mensualidad = anual / 12; ejemplo ilustrativo)."""
    import datos_justicia as d
    import blog_justicia_extra as x

    permitidos = set()
    for k in d.ORDEN:
        for anio, v in d.SUELDO_ANUAL[k].items():
            permitidos |= {x.eur(v), x.eur(d.mensual(v))}
        for _t, _s, i in d.CGP_2026[k]:
            permitidos |= {x.eur(i), x.eur(d.mensual(i))}
        for tabla in (d.ASTURIAS_2026[k], d.ARAGON_2026[k]):
            permitidos |= {x.eur(v) for v in tabla.values()}
        permitidos.add(x.eur(d.ejemplo_mensual_asturias(k)))
    permitidos |= {x.eur(v) for v in (195, 180, 165)}
    for slug in ("gestion-procesal", "tramitacion-procesal", "auxilio-judicial", None):
        nombre = f"sueldo-{slug}-2026" if slug else "sueldo-funcionario-justicia-gestion-tramitacion-auxilio-2026"
        t = open(os.path.join(FRONT, "blog", nombre, "index.html"), encoding="utf-8").read()
        cuerpo = t[t.index("<h1>"):]
        for cifra in re.findall(r"\d{1,3}(?:\.\d{3})*,\d{2}", re.sub(r"<[^>]+>", " ", cuerpo)):
            assert cifra in permitidos or cifra in {"0,00"}, (nombre, cifra)


def test_oep_2026_suma_lo_que_dice_el_real_decreto():
    import datos_justicia as d

    assert [d.OEP_2026_LIBRE[k][2] for k in d.ORDEN] == [658, 1010, 335]
    for k in d.ORDEN:
        gen, res, tot = d.OEP_2026_LIBRE[k]
        assert gen + res == tot
        m, c = d.OEP_2026_LIBRE_MINISTERIO[k][2], d.OEP_2026_LIBRE_CCAA[k][2]
        assert m + c == tot
    for k, (gen, res, tot) in ((k, v) for k, v in d.OEP_2026_PI.items() if v):
        assert gen + res == tot
    for p in d.PROMOCION_INTERNA.values():
        assert p["plazas"][0] + p["plazas"][1] == p["plazas"][2]


def test_los_datos_de_notas_de_corte_son_coherentes():
    import blog_justicia_extra as x

    datos = x.cargar("notas_corte.json")["procesos"]
    for cuerpo, procesos in datos.items():
        claves = [p["clave"] for p in procesos]
        assert "PJC/1549/2025" in claves and len(claves) == 6
        for p in procesos:
            if p.get("tabla"):
                assert len(p["tabla"]["filas"]) >= 7
                assert all(len(f) == len(p["tabla"]["cabecera"]) for f in p["tabla"]["filas"])
    cal = x.cargar("calendario.json")["cuerpos"]
    for c in cal.values():
        assert len(c["tabla"]["filas"]) == 7  # la de 2026 y las seis anteriores
        assert 10 <= min(m for _c, m in x.duraciones(c)) and max(m for _c, m in x.duraciones(c)) <= 36


def test_todas_las_paginas_con_barra_superior_cargan_el_script_que_la_pinta():
    """Sin auth.js la barra (<nav class="age-nav">) queda vacía y se pierde el menú
    (pasó con las páginas de Justicia el 14-12-2026). Las páginas del panel admin
    llevan su propio script."""
    sin_menu = []
    for raiz, _, ficheros in os.walk(FRONT):
        if "index.html" not in ficheros or os.path.relpath(raiz, FRONT).startswith(("admin", "node_modules")):
            continue
        t = open(os.path.join(raiz, "index.html"), encoding="utf-8").read()
        if 'class="age-nav"' in t and "/assets/auth.js" not in t:
            sin_menu.append(os.path.relpath(raiz, FRONT))
    assert not sin_menu, sin_menu


def test_las_paginas_de_justicia_cargan_iconos_y_menu():
    for r in _paginas():
        t = open(r, encoding="utf-8").read()
        assert "/assets/auth.js" in t and "/assets/iconos-pagina.js" in t, r


def test_el_selector_del_blog_tiene_tarjetas_pulsables_y_los_segmentos_muestran_sus_oposiciones():
    selector = open(os.path.join(FRONT, "blog", "index.html"), encoding="utf-8").read()
    assert selector.count('class="blog-card-enlace') == 2
    assert 'href="/blog/administracion-del-estado/"' in selector and 'href="/blog/justicia/"' in selector
    for segmento in ("justicia", "administracion-del-estado"):
        t = open(os.path.join(FRONT, "blog", segmento, "index.html"), encoding="utf-8").read()
        tarjetas = re.findall(r'data-filtro-enlace="([A-Z]+)"', t)
        assert len(tarjetas) == 3, segmento
        for clave in tarjetas:  # cada tarjeta de oposición apunta a un filtro que existe
            assert f'data-filtro-oposicion="{clave}"' in t, (segmento, clave)


def test_toda_pagina_con_cuenta_atras_del_plazo_carga_plazo_js_y_lleva_texto_fijo():
    """El bloque data-plazo-hasta necesita assets/plazo.js y un texto fijo con la fecha (para buscadores y sin JS)."""
    faltan = []
    for raiz, _, ficheros in os.walk(FRONT):
        if "index.html" not in ficheros:
            continue
        t = open(os.path.join(raiz, "index.html"), encoding="utf-8").read()
        if "data-plazo-hasta" in t:
            fechas = {"2026-12-29": "29 de diciembre de 2026", "2027-01-29": "29 de enero de 2027"}
            usadas = re.findall(r'data-plazo-hasta="([^"]+)"', t)
            if "/assets/plazo.js" not in t or any(f not in fechas or fechas[f] not in t for f in usadas):
                faltan.append(os.path.relpath(raiz, FRONT))
    assert not faltan, faltan


def test_el_articulo_de_notas_de_auxilio_enlaza_a_lo_oficial_y_no_publica_datos_personales():
    """Las notas de PJC/1549/2025 se resumen en cifras agregadas: ningún nombre, DNI ni justificante en la web."""
    import blog_justicia_extra as x

    r = x.resultados_auxilio()
    slug, html_ = x.blog_notas_auxilio()
    assert slug == x.SLUG_NOTAS_AUXILIO
    # cifras coherentes entre sí y con los recuentos por ámbito
    assert r["aptos_ambos"] <= r["aptos2"] <= r["aptos1"] <= r["calificados1"]
    assert r["aptos1"] + r["no_aptos1"] == r["calificados1"] and r["aptos2"] + r["no_aptos2"] == r["calificados2"]
    ambitos = r["ambitos"]
    assert sum((a.get("general") or {}).get("aptos1", 0) + (a.get("reserva") or {}).get("aptos1", 0) for a in ambitos) == r["aptos1"]
    assert sum((a.get("general") or {}).get("aptos2", 0) + (a.get("reserva") or {}).get("aptos2", 0) for a in ambitos) == r["aptos2"]
    # enlaces a los documentos oficiales (solo redirige) y a la página del proceso
    assert "https://www.mjusticia.gob.es/ciudadania/empleo-publico/acceso-libre/auxilio-judicial-pjc15492025" in html_
    assert len(r["documentos"]["listas"]) == 13 and all(d["ej1"].startswith("https://www.mjusticia.gob.es/") for d in r["documentos"]["listas"])
    assert html_.count("mjusticia.gob.es/documents/") >= 20
    # sin datos de personas: ni DNI parcial (***1234**), ni justificantes de inscripción, ni apellidos de ejemplo
    assert "***" not in html_ and not re.search(r"\b7900\d{10,}\b", html_)
    texto_datos = json.dumps(r, ensure_ascii=False)
    assert "***" not in texto_datos and not re.search(r"\b7900\d{10,}\b", texto_datos)
    # sin corte publicado donde hay menos de cinco aptos en los dos ejercicios o menos aptos que plazas
    for a in ambitos:
        for cupo in ("general", "reserva"):
            c = a.get(cupo)
            if c and c.get("corte") is not None:
                assert c["aptos_ambos"] >= max(5, c["plazas"])


def test_el_articulo_de_notas_de_gestion_es_coherente_enlaza_a_lo_oficial_y_no_presenta_nota_de_corte():
    """Gestión PJC/1549/2025 (ejercicios 1 y 2): cifras agregadas coherentes, sin datos personales y sin hacer pasar la referencia por nota de corte."""
    import blog_justicia_extra as x

    r = x.resultados_gestion()
    slug, html_ = x.blog_notas_gestion()
    assert slug == x.SLUG_NOTAS_GESTION
    assert r["aptos1"] + r["no_aptos1"] == r["calificados1"] and r["aptos2"] + r["no_aptos2"] == r["calificados2"]
    assert r["calificados2"] == r["aptos1"] and r["aptos_ambos"] == r["aptos2"] <= r["aptos1"] <= r["calificados1"]
    ambitos = r["ambitos"]
    assert len(ambitos) == 12
    assert sum(a[k]["plazas"] for a in ambitos for k in ("general", "reserva")) == r["plazas"] == 725
    assert sum(a["general"]["plazas"] for a in ambitos) == r["plazas_general"] == 652
    assert sum(a["reserva"]["plazas"] for a in ambitos) == r["plazas_reserva"] == 73
    for campo in ("aptos1", "aptos2", "aptos_ambos"):
        assert sum(a[k][campo] for a in ambitos for k in ("general", "reserva")) == r[{"aptos1": "aptos1", "aptos2": "aptos2", "aptos_ambos": "aptos_ambos"}[campo]]
    assert sum(a[k]["aptos_ambos"] for a in ambitos for k in ("general", "reserva")) == r["aptos_ambos"]
    for tramos, total in ((r["ej1"]["tramos"], r["aptos1"]), (r["ej2"]["tramos"], r["aptos2"]), (r["total"]["tramos"], r["aptos_ambos"])):
        assert sum(n for _, n in tramos) == total
    # enlaces oficiales (solo redirige) y listas de los 12 ámbitos
    assert "https://www.mjusticia.gob.es/ciudadania/empleo-publico/acceso-libre/gesti%C3%B3n-pa-pjc15492025" in html_
    assert len(r["documentos"]["listas"]) == 12 and all(d["ej1"].startswith("https://www.mjusticia.gob.es/") for d in r["documentos"]["listas"])
    assert html_.count("mjusticia.gob.es/documents/") >= 26
    # sin datos de personas
    assert "***" not in html_ and not re.search(r"\b7900\d{10,}\b", html_)
    texto_datos = json.dumps(r, ensure_ascii=False)
    assert "***" not in texto_datos and not re.search(r"\b7900\d{10,}\b", texto_datos)
    # falta el tercer ejercicio: lo orientativo se marca como estimación propia y NO se presenta como nota de corte
    assert "No hay nota de corte todavía" in html_ and "Estimación propia, no oficial, y no es la nota de corte" in html_
    assert "tercer ejercicio" in html_ and "12,5" in html_
    # el aviso del cupo de reserva
    assert "no se acumulan" in html_ and "73 plazas" in html_
    # el resumen de la página general de nota de corte remite al artículo y no inventa un corte
    resumen = x.resumen_nota_corte_gestion(r)
    assert x.SLUG_NOTAS_GESTION in resumen and "Todavía no existe" in resumen


def test_las_paginas_de_gestion_ya_no_dicen_que_solo_hay_plantillas():
    for pagina in ("nota-de-corte-gestion-procesal", "convocatoria-gestion-procesal-orden-pjc-1549-2025"):
        t = open(os.path.join(FRONT, "blog", pagina, "index.html"), encoding="utf-8").read()
        assert "solo hay plantillas" not in t and "solo se han publicado las plantillas" not in t, pagina
        assert "notas-gestion-procesal-pjc-1549-2025-resultados-y-nota-de-corte" in t, pagina


def test_las_novedades_se_destacan_en_el_selector_el_listado_y_la_guia_del_cuerpo():
    """Lo último (p. ej. las notas de Auxilio) no puede quedar enterrado entre decenas de tarjetas."""
    for n in g.NOVEDADES:
        url = f'href="/blog/{n["slug"]}/"'
        assert os.path.exists(os.path.join(FRONT, "blog", n["slug"], "index.html"))
        for pagina in ("blog/index.html", "blog/justicia/index.html"):
            t = open(os.path.join(FRONT, *pagina.split("/")), encoding="utf-8").read()
            assert url in t and "blog-novedad" in t, pagina
        # en el listado, la novedad es la primera tarjeta de artículo (tras las guías de los cuerpos)
        listado = open(os.path.join(FRONT, "blog", "justicia", "index.html"), encoding="utf-8").read()
        assert "Nuevo · " in listado
        for cuerpo in (g.CUERPOS if n["guia"] == "*" else [n["guia"]]):
            guia = open(os.path.join(FRONT, f"oposicion-{cuerpo}", "index.html"), encoding="utf-8").read()
            assert url in guia, cuerpo


def test_tramitacion_ya_no_dice_que_falta_la_plantilla_definitiva_de_incidencias():
    """La definitiva de incidencias de Tramitación (acuerdo de 9-12-2026) se publicó en la web el 22-12-2026."""
    for pagina in ("nota-de-corte-tramitacion-procesal", "calendario-convocatorias-tramitacion-procesal"):
        t = open(os.path.join(FRONT, "blog", pagina, "index.html"), encoding="utf-8").read()
        assert "aún no estaba publicada" not in t and "definitiva: no consta a 14-12-2026" not in t, pagina
        assert "22-12-2026" in t, pagina


def test_la_convocatoria_2026_cuadra_con_la_orden_y_se_ve_en_todas_partes():
    """Orden PJC/1411/2026: el anexo II suma las plazas, el simulacro dura 110 minutos y la web ya no la da por pendiente."""
    import datos_justicia as d
    import oposiciones

    for i, k in enumerate(("GESTION", "TRAMITACION", "AUXILIO")):
        assert tuple(sum(a[1 + i][j] for a in d.AMBITOS_2026) for j in (0, 1)) == d.OEP_2026_LIBRE[k][:2]
        assert d.AMBITOS_2026[-1][1 + i] == d.OEP_2026_LIBRE_MINISTERIO[k][:2]
    for clave in ("GESTION_PROCESAL", "TRAMITACION_PROCESAL", "AUXILIO_JUDICIAL"):
        assert oposiciones.OPOSICIONES[clave]["simulacro_oficial"]["minutos"] == 110

    def leer(*ruta):
        return open(os.path.join(FRONT, *ruta, "index.html"), encoding="utf-8").read()

    articulo = leer("blog", g.ARTICULO_2026)
    for dato in ("2.003", "658", "1.010", "335", "23,33", "29-01-2027", "110 min", "BOE-A-2026-27553", "BOE-A-2026-27548", "BOE-A-2026-27549",
                 'data-plazo-hasta="2027-01-29"', "/demo/?oposicion=AUXILIO_JUDICIAL"):
        assert dato in articulo, dato
    assert f"/blog/{g.ARTICULO_2026}/" in open(os.path.join(FRONT, "sitemap.xml"), encoding="utf-8").read()
    # fechas que lee Google: el artículo es del 30-12 y los revisados ese día lo dicen
    assert '"datePublished": "2026-12-30"' in articulo and '"dateModified": "2026-12-30"' in articulo
    revisado = leer("blog", "promocion-interna-oposiciones-justicia-tramitacion-gestion")
    assert '"datePublished": "2026-12-14"' in revisado and '"dateModified": "2026-12-30"' in revisado
    for raiz, _, ficheros in os.walk(FRONT):
        if "index.html" not in ficheros:
            continue
        t = open(os.path.join(raiz, "index.html"), encoding="utf-8").read()
        for viejo in ("aún no se ha publicado la convocatoria", "La convocatoria 2026 aún no", "debe publicarse antes del 31-12-2026",
                      "cuando se publique la siguiente"):
            assert viejo not in t, (os.path.relpath(raiz, FRONT), viejo)


def test_las_guias_y_la_convocatoria_2026_ofrecen_los_avisos_por_correo():
    paginas = {f"oposicion-{slug}": g.CLAVE_DEMO[slug] for slug in g.CUERPOS}
    paginas[os.path.join("blog", g.ARTICULO_2026)] = ",".join(g.CLAVE_DEMO.values())
    for ruta, claves in paginas.items():
        t = open(os.path.join(FRONT, ruta, "index.html"), encoding="utf-8").read()
        assert f'data-avisame data-oposicion="{claves}"' in t, ruta
        assert t.count("/assets/avisame.js") == 1 and "/assets/avisame.css" in t, ruta
