"""Extractor/etiquetado/carga de exámenes oficiales de Justicia (sin PDF ni Firestore)."""
import json
import os

import pytest

import cargar_examen_oficial_justicia as carga
import etiquetar_examenes_justicia as et
import extraer_examenes_justicia as ex
from especificaciones_temario import justicia_comun as c

CUADERNILLO = """Página 1 de 2 GES LI - TA
1. Según el artículo 198 de la LEC, en los Tribunales colegiados:
a) Votará primero el más antiguo.
b) Votará último el ponente.
c) La votación es pública.
d) Ninguna es correcta.
2.-Señale la respuesta correcta sobre plazos:
a) Los plazos son naturales.
b) Los plazos
pueden prorrogarse.
c) Cómputo de días inhábiles.
d) Ninguna.
3 El juez podrá acordar la detención de la correspondencia:
a) Hasta tres meses.
b) Hasta seis meses.
c) Hasta un año.
a) Hasta dos años.
Página2de2GESLI
RESERVA.
4. Pregunta de reserva:
e) Uno.
f) Dos.
g) Tres.
h) Cuatro.
"""

PLANTILLA = """MINISTERIO
Nº 1
A
Nº 2
Nº 3
C
RESERVA
Nº 4
D
"""


def test_parsea_cuadernillo_con_numeracion_y_rotulos_irregulares():
    r = ex.parsear_cuadernillo(CUADERNILLO)
    nums = [p["numero"] for p in r["preguntas"]]
    assert nums == [1, 2, 3, 4]
    p2 = r["preguntas"][1]
    assert p2["pregunta"] == "Señale la respuesta correcta sobre plazos:"
    assert p2["opciones"]["B"] == "Los plazos pueden prorrogarse."
    # a) repetida como 4.ª opción y e) f) g) h): se toman por posición
    assert set(r["preguntas"][2]["opciones"]) == {"A", "B", "C", "D"}
    assert r["preguntas"][2]["opciones"]["D"] == "Hasta dos años."
    assert r["preguntas"][3]["opciones"]["D"] == "Cuatro."
    assert r["preguntas"][3]["reserva_marcada"] is True
    assert r["preguntas"][0]["reserva_marcada"] is False
    assert not any("Página" in p["opciones"]["D"] for p in r["preguntas"])


def test_plantilla_celda_vacia_es_anulada():
    assert ex.parsear_plantilla(PLANTILLA) == {1: "A", 2: None, 3: "C", 4: "D"}


def test_emparejamiento_modelo_b_compara_texto_de_la_respuesta():
    a = [{"numero": 1, "pregunta": "¿Cuál?", "opciones": {"A": "uno", "B": "dos", "C": "tres", "D": "cuatro"}}]
    b = [{"numero": 7, "pregunta": "¿Cuál?", "opciones": {"A": "cuatro", "B": "tres", "C": "uno", "D": "dos"}}]
    ok, disc, sin = ex.comprobar_modelo_b(a, {1: "A"}, b, {7: "C"})
    assert (ok, disc, sin) == (1, [], [])
    ok, disc, sin = ex.comprobar_modelo_b(a, {1: "A"}, b, {7: "D"})
    assert len(disc) == 1


def test_etiquetado_por_norma_y_articulo():
    filas = et.indice_temas(c.GESTION, c.BLOQUES_GESTION)
    tema, _ = et.etiquetar_pregunta("Según el artículo 212 de la LEC, las sentencias:", filas)
    assert tema == "bloque_02-tema_16"  # resoluciones judiciales = tema 21 oficial
    tema, motivo = et.etiquetar_pregunta("Pregunta sin cita legal alguna", filas)
    assert tema is None and "sin norma" in motivo


def test_los_datos_cargados_son_consistentes():
    ruta = os.path.join(carga.DIR_DATOS)
    ficheros = [f for f in os.listdir(ruta) if f.startswith("justicia_gestion_pjc_")]  # 2024-2025
    assert len(ficheros) == 13
    for f in ficheros:
        with open(os.path.join(ruta, f), encoding="utf-8") as fh:
            d = json.load(fh)
        for p in d["preguntas"]:
            assert set(p["opciones"]) == {"A", "B", "C", "D"}, (f, p["numero"])
            assert all(p["opciones"].values()), (f, p["numero"])
            assert p["pregunta"], (f, p["numero"])
            assert p["anulada"] == (p["respuesta_correcta"] is None) or p["numero"] in (27, 75, 7, 9, 79, 98, 103), (f, p["numero"])


def test_carga_anuladas_y_casos_no_entran_en_el_pool():
    docs = [x for x in carga.construir_documentos()
            if x[0] == "examenes_oficiales_GESTION_PROCESAL" and x[2]["convocatoria"].startswith("PJC/")]
    preguntas = [d for _c, _i, d in docs if d["tipo"] == "pregunta"]
    casos = [d for _c, _i, d in docs if d["tipo"] == "caso_practico"]
    assert len(casos) == 6 and all(d["activa"] is False for d in casos)
    assert all(not d["activa"] for d in preguntas if d["anulada"])
    assert all(d["respuesta_correcta"] in "ABCD" and d["respuesta_correcta"] for d in preguntas if not d["anulada"])
    ids = [i for _c, i, _d in docs]
    assert len(ids) == len(set(ids))
    # sin decisión de vigencia, las marcadas quedan inactivas
    assert all(not d["activa"] for d in preguntas if d.get("revisar_vigencia"))
    assert {col for col, _i, _d in docs} == {"examenes_oficiales_GESTION_PROCESAL"}


def test_decision_de_vigencia_reactiva(tmp_path):
    import shutil
    dest = tmp_path / "j"
    shutil.copytree(carga.DIR_DATOS, dest)
    os.remove(dest / "vigencia_gestion.json")  # sin decisiones, las preguntas marcadas quedan pendientes
    docs = carga.construir_documentos(str(dest))
    marcada = next((i, d) for _c, i, d in docs if d.get("revisar_vigencia") and d["convocatoria"].startswith("PJC/")
                   and d["examen"].endswith("(ordinario)"))
    numero = marcada[1]["numero"]
    clave = None
    for f in os.listdir(dest):
        if f.startswith("justicia_gestion_") and marcada[1]["convocatoria"].lower().replace("/", "_") in f:
            with open(dest / f, encoding="utf-8") as fh:
                e = json.load(fh)
            if e["ejercicio"] != "2" and carga.nombre_examen(e) == marcada[1]["examen"]:
                clave = ex.clave_pregunta(e, numero)
    assert clave
    (dest / "vigencia_gestion.json").write_text(json.dumps({clave: {"estado": "vigente"}}), encoding="utf-8")
    nuevo = {i: d for _c, i, d in carga.construir_documentos(str(dest))}
    assert nuevo[marcada[0]]["activa"] is True and nuevo[marcada[0]]["revisar_vigencia"] is False


def test_decisiones_de_vigencia_reales_son_coherentes():
    docs = [d for c, _i, d in carga.construir_documentos()
            if c == "examenes_oficiales_GESTION_PROCESAL" and d["tipo"] == "pregunta" and d["convocatoria"].startswith("PJC/")]
    assert not any(d.get("revisar_vigencia") for d in docs)  # todas las marcadas ya tienen decisión
    obsoletas = [d for d in docs if d.get("nota_vigencia") and not d["activa"] and not d["anulada"]]
    assert len(obsoletas) == 6


def test_auxilio_se_carga_con_dos_casos_y_estados_de_revision():
    docs = [x for x in carga.construir_documentos()
            if x[0] == "examenes_oficiales_AUXILIO_JUDICIAL" and x[2]["convocatoria"].startswith("PJC/")]
    casos = [d for _c, _i, d in docs if d["tipo"] == "caso_practico"]
    assert len(casos) == 12 and all(d["activa"] is False for d in casos)  # 2 casos x 6 exámenes de 2.º ejercicio
    assert {d["caso"] for d in casos} == {1, 2}
    preguntas = [d for _c, _i, d in docs if d["tipo"] == "pregunta"]
    descartadas = [d for d in preguntas if d.get("estado_revision") == "descartada"]
    pendientes = [d for d in preguntas if d.get("estado_revision") == "pendiente"]
    assert len(descartadas) == 4 and len(pendientes) == 0  # la dudosa de PJC/64/2024 se revisó a mano y quedó vigente
    assert all(not d["activa"] for d in descartadas + pendientes)
    assert all(d.get("motivo_revision") for d in descartadas + pendientes)


def test_tramitacion_la_plantilla_va_en_una_fila_aparte_y_la_rectificada_manda():
    filas = [
        {"convocatoria": "O1", "examen": "ordinario", "ejercicio": "1", "modelo": "A", "cuadernillo": "c1.pdf",
         "plantilla_definitiva": "", "plantilla_provisional": "", "notas": ""},
        {"convocatoria": "O1", "examen": "ordinario", "ejercicio": "3", "modelo": "A", "cuadernillo": "c3.pdf",
         "plantilla_definitiva": "", "plantilla_provisional": "", "notas": ""},
        {"convocatoria": "O1", "examen": "ordinario", "ejercicio": "T", "modelo": "A", "cuadernillo": "",
         "plantilla_definitiva": "pl.pdf | pl-rectificada.pdf", "plantilla_provisional": "", "notas": ""},
        {"convocatoria": "O1", "examen": "incidencias", "ejercicio": "1", "modelo": "-", "cuadernillo": "i1.pdf",
         "plantilla_definitiva": "", "plantilla_provisional": "", "notas": ""},
        {"convocatoria": "O1", "examen": "incidencias", "ejercicio": "T", "modelo": "-", "cuadernillo": "",
         "plantilla_definitiva": "", "plantilla_provisional": "inc-prov.pdf", "notas": ""},
    ]
    unidas = ex.unir_plantillas(filas)
    assert [f["plantilla_definitiva"] for f in unidas] == ["pl-rectificada.pdf", "pl-rectificada.pdf", "inc-prov.pdf"]
    assert "PROVISIONAL" in unidas[2]["notas"] and "PROVISIONAL" not in unidas[0]["notas"]


def test_pie_de_pagina_con_letras_separadas_y_rotulo_de_reserva_partido():
    assert ex._limpiar("Acceso.  P á g i n a 8 | 14 EJERCICIO 1 TEST A TRAMITACION LIBRE") == "Acceso."
    assert ex._limpiar("Una opción. PREGUNTAS DE") == "Una opción."
    assert ex._limpiar("PREGUNTAS DE RESERVA") == "RESERVA"


def test_pie_de_pagina_en_orden_inverso_de_tramitacion_2024():
    assert ex._limpiar("Provincia. E j e r c i c i o 1 T r a m i t a c i ó n, t u r n o l i b r e - P á g i n a 4 | 21") == "Provincia."
    assert ex._limpiar("Ministerio Fiscal. E J E R C I C I O 2 C A S O P R Á C T I C O P á g i n a 3 | 4") == "Ministerio Fiscal."
    assert ex._limpiar("El Ministerio Fiscal. Primer ejercicio.- Test.- Tramitación PA, turno libre.- Página 7 | 17") == "El Ministerio Fiscal."
    assert ex._limpiar("Ctrl+P Tercer ejercicio.-Word 2019.- Tramitación, turno libre.- Página 3 | 5") == "Ctrl+P"


def test_ninguna_opcion_cargada_lleva_pie_de_pagina():
    import glob
    import json
    import os
    import re
    for ruta in glob.glob(os.path.join(os.path.dirname(ex.__file__), "datos_examenes", "justicia", "justicia_*.json")):
        texto = open(ruta, encoding="utf-8").read()
        assert not re.search(r"P\s?á\s?g\s?i\s?n\s?a\s*\d+\s*\|\s*\d+", texto), os.path.basename(ruta)
        json.loads(texto)


def test_la_inicial_de_un_nombre_propio_no_es_una_opcion():
    c = ex.parsear_cuadernillo("1.- D. Eduardo podrá proponer reconvención:\na) Sí.\nb) No.\nc) Quizá.\nd) Nunca.\n"
                               "2.- Otra pregunta:\na) Uno.\nb) Dos.\nc) Tres.\nd) Cuatro.\n")
    assert c["preguntas"][0]["pregunta"].startswith("D. Eduardo")
    assert len(c["preguntas"][0]["opciones"]) == 4


def test_plantilla_con_nº_en_minuscula_y_celda_anulada():
    r = ex.parsear_plantilla("nº 1\nC\nnº 2\nANULADA\nnº 3\nA\n")
    assert r == {1: "C", 2: None, 3: "A"}


def test_plantilla_con_reserva_numerada_desde_uno_no_pisa_las_primeras_respuestas():
    texto = "\n".join(f"nº {n}\nA" for n in range(1, 101)) + "\nRESERVA\n" + "\n".join(f"nº {n}\nD" for n in (1, 2, 3, 4))
    r = ex.parsear_plantilla(texto)
    assert all(r[n] == "A" for n in range(1, 101))
    assert [r[n] for n in (101, 102, 103, 104)] == ["D"] * 4


def test_un_modelo_b_que_no_concuerda_con_el_a_excluye_el_examen(tmp_path):
    # contraste A/B: más de 3 discrepancias y >5 % => la plantilla no corresponde al cuadernillo
    pa = [{"numero": n, "pregunta": f"Pregunta {n}", "opciones": {k: f"{k}{n}" for k in "ABCD"}} for n in range(1, 21)]
    pb = [dict(p, numero=p["numero"] + 100) for p in pa]
    ra = {p["numero"]: "A" for p in pa}
    rb = {p["numero"]: "B" for p in pb}
    ok, disc, sin = ex.comprobar_modelo_b(pa, ra, pb, rb)
    assert ok == 20 and len(disc) == 20 and not sin


def test_convocatorias_antiguas_solo_se_publican_con_decision_de_vigencia(tmp_path):
    import shutil
    dest = tmp_path / "j"
    shutil.copytree(carga.DIR_DATOS, dest)
    for f in os.listdir(dest):  # sin decisiones de vigencia no se publica nada de las convocatorias antiguas
        if f.startswith("vigencia_"):
            os.remove(dest / f)
    docs = [d for _c, _i, d in carga.construir_documentos(str(dest))
            if d["tipo"] == "pregunta" and d["convocatoria"].startswith("JUS/") and not d["anulada"]]
    assert docs and all(not d["activa"] and d.get("estado_revision") == "pendiente" for d in docs)
