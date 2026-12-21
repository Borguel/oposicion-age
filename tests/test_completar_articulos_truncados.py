import completar_articulos_truncados as c

BOE = {
    "art:1": {"titulo": "Artículo 1", "derogado": False,
              "texto": "Artículo 1. Objeto.\nEsta ley regula el procedimiento aplicable a todas las solicitudes presentadas ante la oficina competente "
                       "y establece los plazos máximos de resolución que deberán respetarse en cada caso concreto sin excepción alguna."},
    "art:2": {"titulo": "Artículo 2", "derogado": False, "texto": "Artículo 2. Ámbito.\nSe aplica a todas las oficinas del territorio nacional."},
}
CTX = {"op": "AGE", "bloque": "b", "tema": "t", "norma": "N", "boe_id": "X"}
CORTO = "Artículo 1. Objeto.\nEsta ley regula el procedimiento aplicable a todas las solicitudes presentadas ante la oficina competente"
COLA = "y establece los plazos máximos de resolución que deberán respetarse en cada caso concreto sin excepción alguna."


def _fichas(*textos):
    return [{"id": f"f{i}", "texto": t} for i, t in enumerate(textos)]


def test_completa_un_articulo_cortado_y_retira_la_continuacion_desplazada():
    fichas = _fichas(CORTO, "Texto de otra cosa.", COLA + " Artículo 2. Ámbito.\nSe aplica a todas las oficinas del territorio nacional.")
    acc, _ = c.planificar_norma(fichas, BOE, CTX)
    assert len(acc) == 1 and acc[0]["ficha"] == "f0" and acc[0]["retirar"]["ficha"] == "f2"
    ed = c._ediciones(acc)
    nuevo0, n0, _ = c.aplicar_texto(fichas[0]["texto"], ed[("AGE", "b", "t", "f0")])
    nuevo2, n2, _ = c.aplicar_texto(fichas[2]["texto"], ed[("AGE", "b", "t", "f2")])
    assert nuevo0.strip() == BOE["art:1"]["texto"].strip()
    assert nuevo2.strip().startswith("Artículo 2") and COLA not in nuevo2


def test_no_toca_lo_que_ya_continua_en_la_ficha_siguiente():
    fichas = _fichas(CORTO, COLA + "\nArtículo 2. Ámbito.\nSe aplica a todas las oficinas del territorio nacional.")
    assert c.planificar_norma(fichas, BOE, CTX)[0] == []


def test_si_la_continuacion_se_perdio_solo_completa():
    fichas = _fichas(CORTO, "otra frase suelta que no tiene relación con lo anterior en absoluto.")
    acc, _ = c.planificar_norma(fichas, BOE, CTX)
    assert len(acc) == 1 and acc[0]["retirar"] is None


def test_no_aplica_si_el_texto_cambio_desde_la_vista_previa():
    fichas = _fichas(CORTO, "Otra cosa.")
    acc, _ = c.planificar_norma(fichas, BOE, CTX)
    nuevo, n, om = c.aplicar_texto(CORTO.replace("regula", "modifica") + " (modificado)", c._ediciones(acc)[("AGE", "b", "t", "f0")])
    assert n == 0 and om and "modifica" in nuevo


def test_tras_completar_ya_no_hay_nada_que_hacer():
    fichas = _fichas(BOE["art:1"]["texto"] + "\n\n", "Artículo 2. Ámbito.\nSe aplica a todas las oficinas del territorio nacional.")
    assert c.planificar_norma(fichas, BOE, CTX)[0] == []


def test_forzar_sustituye_un_articulo_reformado_dentro_de_una_ficha():
    viejo = "Artículo 1. Objeto.\nEsta ley regula el procedimiento aplicable a todas las solicitudes presentadas ante la oficina antigua y establece los plazos máximos de resolución que deberán respetarse en cada caso concreto sin excepción alguna."
    fichas = _fichas(viejo + "\n\nArtículo 2. Ámbito.\nSe aplica a todas las oficinas del territorio nacional.")
    assert c.planificar_norma(fichas, BOE, CTX)[0] == []
    acc, _ = c.planificar_norma(fichas, BOE, CTX, forzar={"AGE/b/t/art:1"})
    assert len(acc) == 1
    nuevo, n, _ = c.aplicar_texto(fichas[0]["texto"], c._ediciones(acc)[("AGE", "b", "t", "f0")])
    assert "oficina competente" in nuevo and "antigua" not in nuevo and "Artículo 2. Ámbito" in nuevo


def test_forzar_no_toca_un_texto_que_es_otro_articulo():
    fichas = _fichas("Artículo 1. Otra cosa.\nTexto completamente distinto que no tiene nada que ver con el artículo vigente de la norma.")
    acc, man = c.planificar_norma(fichas, BOE, CTX, forzar={"AGE/b/t/art:1"})
    assert acc == [] and man


def test_forzar_con_ancla_web_trae_la_tabla_y_retira_la_cabeza_desplazada():
    web = ("Artículo 1. Objeto.\nEsta ley regula las edades según el siguiente cuadro:\nAño | Edad\n2013 | 65 años.\n2014 | 65 años y 1 mes.\n2015 | 65 años y 2 meses.\n"
           "2016 | 65 años y 4 meses.\n2017 | 65 años y 5 meses.\n2018 | 65 años y 6 meses.\n2019 | 65 años y 8 meses.\n2020 | 65 años y 10 meses.\n"
           "La edad final se aplicará gradualmente teniendo en cuenta la más elevada de las establecidas para cada año en el cuadro anterior.")
    corto = "Artículo 1. Objeto.\nEsta ley regula las edades según el siguiente cuadro:\nAño Edad 2013 65 años.\n2014 65 años y 1 mes."
    # la tabla restante quedó desplazada al principio de la ficha siguiente, antes de la cabecera del artículo 2
    desplazado = ("2015 65 años y 2 meses.\n2016 65 años y 4 meses.\n2017 65 años y 5 meses.\n2018 65 años y 6 meses.\n2019 65 años y 8 meses.\n2020 65 años y 10 meses.\n"
                  "La edad final se aplicará gradualmente teniendo en cuenta la más elevada de las establecidas para cada año en el cuadro anterior.\n")
    fichas = _fichas(corto, desplazado + "Artículo 2. Ámbito.\nSe aplica a todas las oficinas del territorio nacional.")
    acc, _ = c.planificar_norma(fichas, BOE, CTX, forzar={"AGE/b/t/art:1": "a1"}, web_de=lambda bid, ancla: web)
    assert len(acc) == 1 and acc[0]["retirar"] and acc[0]["retirar"]["ficha"] == "f1"
    ed = c._ediciones(acc)
    nuevo0, _, _ = c.aplicar_texto(fichas[0]["texto"], ed[("AGE", "b", "t", "f0")])
    nuevo1, _, _ = c.aplicar_texto(fichas[1]["texto"], ed[("AGE", "b", "t", "f1")])
    assert "2020 | 65 años y 10 meses." in nuevo0 and nuevo1.strip().startswith("Artículo 2")


def test_sueltos_retira_un_duplicado_y_completa_un_incompleto_sin_tocar_cabeceras():
    import auditar_fragmentos_sueltos as fr
    b = {"art:1": {"titulo": "Artículo 1", "derogado": False, "texto": "Artículo 1. Uno.\n" + " ".join(f"alfa{i}" for i in range(60))},
         "art:2": {"titulo": "Artículo 2", "derogado": False, "texto": "Artículo 2. Dos.\n" + " ".join(f"beta{i}" for i in range(60))},
         "art:3": {"titulo": "Artículo 3", "derogado": False, "texto": "Artículo 3. Tres.\n" + " ".join(f"gamma{i}" for i in range(60))}}
    A1 = " ".join(f"alfa{i}" for i in range(60))
    B2 = " ".join(f"beta{i}" for i in range(60))
    G3 = " ".join(f"gamma{i}" for i in range(60))
    # duplicado: el art. 2 está entero en su sitio y su texto vuelve a aparecer suelto antes del art. 3
    fichas = _fichas("Artículo 1. Uno.\n" + A1, "Artículo 2. Dos.\n" + B2 + "\nArtículo 3. Tres.\n" + G3, B2 + "\nArtículo 1. Uno.\n" + A1)
    acc, _ = c.planificar_sueltos(fichas, b, CTX)
    assert [a["clase"] for a in acc] == ["duplicado"]
    nuevo, n, _ = c.aplicar_texto(fichas[2]["texto"], c._ediciones(acc)[("AGE", "b", "t", "f2")])
    assert nuevo.strip().startswith("Artículo 1") and "beta5" not in nuevo
    # una cabeza que empieza por «Disposición…» no se toca nunca
    fichas = _fichas("Artículo 1. Uno.\n" + A1, "Disposición adicional trigésima novena. " + B2 + "\nArtículo 3. Tres.\n" + G3)
    assert c.planificar_sueltos(fichas, b, CTX)[0] == []


def test_sueltos_no_retira_el_cuerpo_de_un_precepto_cuya_cabecera_esta_al_final_de_la_ficha_anterior():
    b = {"art:1": {"titulo": "Artículo 1", "derogado": False, "texto": "Artículo 1. Uno.\n" + " ".join(f"alfa{i}" for i in range(60))},
         "disp:disposicion adicional cuadragesima quinta": {"titulo": "x", "derogado": False,
                                                            "texto": "Disposición adicional cuadragésima quinta. Exenciones.\n" + " ".join(f"zeta{i}" for i in range(60))},
         "art:3": {"titulo": "Artículo 3", "derogado": False, "texto": "Artículo 3. Tres.\n" + " ".join(f"gamma{i}" for i in range(60))}}
    A1 = " ".join(f"alfa{i}" for i in range(60))
    fichas = _fichas("Artículo 1. Uno.\n" + A1 + "\nDisposición adicional cuadragésima quinta. Exenciones.",
                     " ".join(f"zeta{i}" for i in range(60)) + "\nArtículo 3. Tres.\n" + " ".join(f"gamma{i}" for i in range(60)))
    acc, man = c.planificar_sueltos(fichas, b, CTX)
    assert acc == [] and man
