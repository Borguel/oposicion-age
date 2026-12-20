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
