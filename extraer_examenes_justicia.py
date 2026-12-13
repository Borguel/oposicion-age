"""Extrae los exámenes oficiales de los Cuerpos Generales de Justicia
(Ministerio de Justicia) de los PDF descargados a JSON limpio.

Es una herramienta de LECTURA: no toca Firestore. Trabaja con la colección
que entrega el dueño por partes (zip con `indice-*.csv`, que empareja cada
cuadernillo con su plantilla, y las carpetas `<cuerpo>/<convocatoria>/`).

Por cada fila del índice (cuerpo, convocatoria, examen, ejercicio, modelo):
  * cuadernillo -> preguntas (enunciado + opciones a-d), incluidas las de
    reserva (101+) y, en el segundo ejercicio, el enunciado del caso;
  * plantilla DEFINITIVA -> letra correcta de cada pregunta. Una celda sin
    letra (o marcada ANULADA) es una pregunta anulada;
  * `ACUERDOS` -> anuladas que el Tribunal declara solo en su acuerdo (en
    algunas convocatorias la plantilla no las marca).

Solo se extrae el modelo A (el B contiene las mismas preguntas en otro
orden); `comprobar_modelo_b` empareja cada pregunta de B con la de A por
texto y comprueba que la respuesta oficial de B apunta al mismo texto.

Uso:
    python extraer_examenes_justicia.py <carpeta_zip_descomprimido> [--salida DIR] [--resumen]
"""
import argparse
import csv
import json
import os
import re
import sys
import unicodedata

import fitz  # PyMuPDF

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Acuerdos del Tribunal Calificador Único que anulan preguntas del PRIMER
# ejercicio ordinario (numeración del modelo A / modelo B). Fuente: PDF
# `acuerdo-plantilla-definitiva*.pdf` de cada convocatoria. Las preguntas de
# reserva (101+) son preguntas válidas: solo se anulan si el acuerdo o la
# plantilla lo dicen.
ACUERDOS = {
    # (cuerpo, convocatoria, examen, ejercicio): {modelo: {números anulados}}
    ("gestion", "PJC/64/2024", "ordinario", "1"): {"A": {7, 75}, "B": {8, 68}},
    ("gestion", "PJC/1437/2024", "ordinario", "1"): {"A": {9, 79, 98, 103}, "B": {82, 52, 71, 103}},
    ("gestion", "PJC/1549/2025", "ordinario", "1"): {"A": {27}, "B": {28}},
    ("auxilio", "PJC/64/2024", "ordinario", "2"): {"A": {105, 109}, "B": {110, 114}},
    ("auxilio", "PJC/1437/2024", "ordinario", "1"): {"A": {24}, "B": {89}},
    ("auxilio", "PJC/1437/2024", "ordinario", "2"): {"A": {131, 139}, "B": {111, 119}},
    ("auxilio", "PJC/1549/2025", "ordinario", "1"): {"A": {69, 64}, "B": {21, 16}},
    ("auxilio", "PJC/1549/2025", "ordinario", "2"): {"A": {111}, "B": {131}},
    # Tramitación (acuerdos de la plantilla definitiva; el 3.er ejercicio es el test de ofimática)
    ("tramitacion", "PJC/64/2024", "ordinario", "1"): {"A": {75}, "B": {20}},
    ("tramitacion", "PJC/64/2024", "ordinario", "2"): {"A": {107}, "B": {105}},
    ("tramitacion", "PJC/64/2024", "ordinario", "3"): {"A": {139}, "B": {139}},  # reserva repetida con la 131
    ("tramitacion", "PJC/1437/2024", "ordinario", "3"): {"A": {120, 126}, "B": {131, 117}},  # 126 A/117 B: acuerdo rectificado 11-05-2026
    ("tramitacion", "PJC/1549/2025", "ordinario", "1"): {"A": {10}, "B": {61}},
    ("tramitacion", "PJC/1549/2025", "ordinario", "3"): {"A": {117, 129}, "B": {130, 122}},
}

# Correcciones de plantilla indicadas en el acuerdo (pregunta A / pregunta B).
# Solo documentan lo que el acuerdo dice haber corregido; manda la plantilla
# definitiva.
CORRECCIONES_PLANTILLA = {
    ("PJC/64/2024", "ordinario", "1"): {"A": {34, 76}, "B": {27, 69}},
}

_PAGINA = re.compile(r"^\s*P[aá]gina\s*\d+\s*de\s*\d+.*$", re.IGNORECASE)
_OPCION = re.compile(r"^([a-hA-H])(?:\)\s*|\.\s+)(.*)$")
_INICIO_PREGUNTA = re.compile(r"^(\d{1,3})(?:\s*(?:\.-|\.|-|\)|,)\s*|\s+|(?=[^\d\s.,\-)]))(.*)$|^(\d{1,3})\s*[.,\-)]*$")
_RESERVA = re.compile(r"^RESERVA\s*[.:]?$", re.IGNORECASE)
_CASO = re.compile(r"^(?:CASO|SUPUESTO)\s+PR[AÁ]CTICO\s*(\d+)?", re.IGNORECASE)


# Los cuadernillos oficiales llevan espacios "falsos" dentro de algunas
# palabras («hubier a», «Mini sterio», «recurso s»): son glifos de espacio de
# anchura menor que la normal (0,15-0,24 del cuerpo de letra frente a 0,28).
UMBRAL_ESPACIO_FALSO = 0.26


def _proporcion_espacios(texto):
    letras = sum(1 for c in texto if not c.isspace())
    return texto.count(" ") / letras if letras else 0.0


def texto_pdf(ruta, quitar_espacios_falsos=False):
    with fitz.open(ruta) as doc:
        if not quitar_espacios_falsos:
            return "\n".join(p.get_text() for p in doc)
        normal = "\n".join(p.get_text() for p in doc)
        lineas = []
        for pagina in doc:
            for bloque in pagina.get_text("rawdict")["blocks"]:
                for linea in bloque.get("lines", []):
                    trozo = []
                    for span in linea["spans"]:
                        tam = span["size"] or 1
                        for ch in span["chars"]:
                            if ch["c"] == " " and (ch["bbox"][2] - ch["bbox"][0]) / tam < UMBRAL_ESPACIO_FALSO:
                                continue
                            trozo.append(ch["c"])
                    lineas.append("".join(trozo))
        sin_falsos = "\n".join(lineas)
        # En algunos cuadernillos (Tramitación 2024-2025) TODOS los espacios son de anchura estrecha: quitarlos
        # dejaría las palabras pegadas. El español normal tiene ~0,16 espacios por letra.
        if _proporcion_espacios(sin_falsos) < 0.10 <= _proporcion_espacios(normal):
            return normal
        return sin_falsos


# Pie de página de Tramitación 2024-2025 (letras separadas): «P á g i n a 8 | 14 EJERCICIO 1 TEST A TRAMITACION LIBRE»
_PIE_PAGINA = re.compile(r"P\s*á\s*g\s*i\s*n\s*a\s*\d+\s*\|\s*\d+\s*EJERCICIO\s*\d[^\n]*?TRAMITACI[OÓ]N\s*LIBRE", re.IGNORECASE)


def _limpiar(texto):
    texto = _PIE_PAGINA.sub(" ", texto)
    texto = unicodedata.normalize("NFC", texto)
    texto = texto.replace(" ", " ").replace("​", "")
    texto = re.sub(r"[ \t]+", " ", texto)
    texto = re.sub(r"^\s*PREGUNTAS\s+DE\s+RESERVA\s*$", "RESERVA", texto)
    texto = re.sub(r"\s*PREGUNTAS\s+DE\s*$", "", texto)  # rótulo «PREGUNTAS DE / RESERVA» partido y pegado a la opción D
    return texto.strip()


# Pie de página pegado a la última línea de la página: «… auxilio judicial. AUXILIO JUDICIAL - MODELO A»
_PIE = re.compile(r"\s*(?:AUXILIO\s*JUDICIAL|TRAMITACI[OÓ]N\s*PROCESAL|GESTI[OÓ]N\s*PROCESAL|GES[_ ]?LI)[^\n]{0,60}?MODELO\s*[AB]\s*$")
# Pie de los exámenes de incidencias: «TEST-AUXILIOJUDICIAL–INCIDENCIAS» pegado al final de la última línea
_PIE_TEST = re.compile(r"\s*TEST\s*[-–]\s*(?:AUXILIO\s*JUDICIAL|TRAMITACI[OÓ]N\s*PROCESAL|GESTI[OÓ]N\s*PROCESAL)\s*[-–]\s*[A-ZÁÉÍÓÚ]+\s*$")
_RESERVA_FINAL = re.compile(r"(?<=[.\w;:)])\s*RESERVA\s*[:.]?\s*$")


def _lineas_cuadernillo(texto):
    lineas = []
    for linea in texto.splitlines():
        if _PAGINA.match(linea):
            continue
        linea = _PIE_TEST.sub("", _PIE.sub("", _limpiar(linea)))
        if _RESERVA_FINAL.search(linea) and not _RESERVA.match(linea):
            linea = _RESERVA_FINAL.sub("", linea)
            if linea:
                lineas.append(linea)
            linea = "RESERVA."  # marcador de reserva pegado al final de la última pregunta ordinaria
        if linea:
            lineas.append(linea)
    return lineas


def _num_y_resto(linea):
    m = _INICIO_PREGUNTA.match(linea)
    if not m:
        return None, None
    if m.group(1) is not None:
        return int(m.group(1)), (m.group(2) or "").strip()
    return int(m.group(3)), ""


def _abre_pregunta(lineas, i):
    numero, _resto = _num_y_resto(lineas[i])
    return numero is not None and any(_OPCION.match(x) for x in lineas[i + 1:i + 10]), numero


def _encontrar_inicio(lineas, desde=0):
    """Índice de la primera línea que abre una pregunta: «N.», «N.-» o «N »
    seguida, en las 10 líneas siguientes, de «a)», y cuya SIGUIENTE pregunta (N+1)
    también aparece poco después con sus opciones -- así no se confunde con las
    instrucciones numeradas de la portada. Se prefiere la que lleva el número 1
    (examen) o >= 100 (casos prácticos). Devuelve (indice, numero)."""
    for solo_validos_de_arranque in (True, False):
        for i in range(desde, len(lineas)):
            ok, numero = _abre_pregunta(lineas, i)
            if not ok or (solo_validos_de_arranque and not (numero == 1 or numero >= 100)):
                continue
            for j in range(i + 1, min(i + 80, len(lineas))):
                ok2, n2 = _abre_pregunta(lineas, j)
                if ok2 and n2 == numero + 1:
                    return i, numero
    return None, None


def unir(partes):
    """Une líneas de un mismo párrafo sin alterar palabras, arreglando solo la
    separación por guion de fin de línea y los espacios sobrantes."""
    texto = ""
    for parte in partes:
        if not texto:
            texto = parte
        elif texto.endswith("-") and parte[:1].islower() and not texto.endswith(" -"):
            texto = texto[:-1] + parte  # palabra partida por guion al final
        else:
            texto += " " + parte
    texto = re.sub(r"\s+([,.;:)])", r"\1", texto)
    texto = re.sub(r"\(\s+", "(", texto)
    texto = re.sub(r"\s{2,}", " ", texto)
    return texto.strip()


def parsear_cuadernillo(texto):
    """-> {"enunciado_caso": str|None, "preguntas": [{numero, pregunta,
    opciones{A..D}}]}. La numeración debe ser correlativa; si una línea no es
    el siguiente número esperado se considera continuación del texto."""
    lineas = _lineas_cuadernillo(texto)
    inicio, primero = _encontrar_inicio(lineas)
    if inicio is None:
        raise ValueError("No se encontró la primera pregunta en el cuadernillo")
    previas = lineas[:inicio]
    enunciado = unir(previas) or None

    # Cuadernillos con varios casos prácticos (p. ej. Auxilio: «CASO PRÁCTICO 1/2»): cada caso lleva su
    # enunciado y sus preguntas. Sin marcadores, todo el texto previo es el enunciado del único caso.
    casos = []
    if any(_CASO.match(x) for x in previas):
        for x in previas:
            if _CASO.match(x):
                casos.append({"num": len(casos) + 1, "lineas": [x]})
            elif casos:
                casos[-1]["lineas"].append(x)

    preguntas = []
    actual = None
    esperado = primero
    en_reserva = False
    for linea in lineas[inicio:]:
        if _CASO.match(linea):
            if actual:
                preguntas.append(actual)
                actual = None
            casos.append({"num": len(casos) + 1, "lineas": [linea]})
            continue
        if _RESERVA.match(linea):
            en_reserva = True
            continue
        numero, resto = _num_y_resto(linea)
        if numero == esperado and (actual is None or len(actual["opciones_partes"]) >= 4):
            if actual:
                preguntas.append(actual)
            actual = {"numero": esperado, "enun_partes": [], "opciones_partes": {}, "_ultima": None,
                      "reserva_marcada": en_reserva, "caso": casos[-1]["num"] if casos else None}
            esperado += 1
            if resto:
                _consumir(actual, resto)
            continue
        if actual is None:
            if casos:
                casos[-1]["lineas"].append(linea)  # enunciado del caso siguiente
            continue
        _consumir(actual, linea)
    if actual:
        preguntas.append(actual)

    salida = []
    for p in preguntas:
        opciones = {k.upper(): unir(v) for k, v in p["opciones_partes"].items()}
        salida.append({
            "numero": p["numero"],
            "pregunta": unir(p["enun_partes"]),
            "opciones": opciones,
            "reserva_marcada": p["reserva_marcada"],
            "rotulos_raros": p.get("rotulos_raros", []),
            "caso": p["caso"],
        })
    return {"enunciado_caso": enunciado, "preguntas": salida,
            "casos": [{"num": c["num"], "enunciado": unir(c["lineas"])} for c in casos]}


def _consumir(actual, linea):
    m = _OPCION.match(linea)
    # «114.- D. Eduardo García…»: la inicial de un nombre propio al principio del enunciado no es una opción.
    if m and re.match(r"^[A-H]\.\s", linea) and not actual["opciones_partes"] and not actual["enun_partes"]:
        m = None
    # El cuadernillo oficial tiene erratas de rotulado (a) b) c) a) / e) f) g)
    # h) / a) d) c) d)): las opciones se toman POR POSICIÓN, sea cual sea la
    # letra impresa, mientras no haya cuatro.
    if m and len(actual["opciones_partes"]) < 4:
        letra = _siguiente_letra(actual)
        if m.group(1).lower() != letra:
            actual.setdefault("rotulos_raros", []).append(m.group(1).lower())
        actual["opciones_partes"][letra] = [m.group(2)] if m.group(2) else []
        actual["_ultima"] = letra
    elif actual["_ultima"]:
        actual["opciones_partes"][actual["_ultima"]].append(linea)
    else:
        # Enunciado que contiene «a) ...» en la misma línea que el número.
        m2 = re.search(r"(?:^|\s)a\)\s*(.*)$", linea)
        if m2 and not actual["opciones_partes"] and not actual["_ultima"] and linea.startswith("a)"):
            actual["opciones_partes"]["a"] = [m2.group(1)]
            actual["_ultima"] = "a"
        else:
            actual["enun_partes"].append(linea)


def _siguiente_letra(actual):
    return "abcd"[len(actual["opciones_partes"])] if len(actual["opciones_partes"]) < 4 else "?"


_NUM = re.compile(r"^N[ºo°]\s*(\d{1,3})$", re.IGNORECASE)


def parsear_plantilla(texto):
    """-> {numero: letra|None}. Una pregunta sin letra detrás (o con el rótulo
    ANULADA cerca) devuelve None = anulada."""
    fichas = [t for t in (_limpiar(x) for x in texto.splitlines()) if t]
    respuestas = {}
    i = 0
    while i < len(fichas):
        m = _NUM.match(fichas[i])
        if m:
            numero = int(m.group(1))
            sig = fichas[i + 1] if i + 1 < len(fichas) else ""
            if re.fullmatch(r"[A-D]", sig):
                respuestas[numero] = sig
                i += 2
                continue
            respuestas.setdefault(numero, None)
        i += 1
    return respuestas


def reservas_de_plantilla(texto):
    """Números de reserva según la plantilla: tras el rótulo «RESERVA», los números
    mayores que todos los vistos antes (la rejilla va en columnas y el rótulo cae junto
    a la última fila de la columna de reserva)."""
    fichas = [t for t in (_limpiar(x) for x in texto.splitlines()) if t]
    vistos, marcador = [], False
    reservas = set()
    for ficha in fichas:
        if re.fullmatch(r"RESERVA\.?:?", ficha, re.IGNORECASE):
            marcador = True
            maximo = max(vistos) if vistos else 0
            continue
        m = _NUM.match(ficha)
        if m:
            n = int(m.group(1))
            if marcador and n > maximo:
                reservas.add(n)
            elif not marcador:
                vistos.append(n)
    return reservas


def _normalizar(texto):
    t = unicodedata.normalize("NFKD", texto.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def comprobar_modelo_b(preguntas_a, resp_a, preguntas_b, resp_b):
    """Empareja B con A por enunciado y compara el TEXTO de la respuesta
    correcta. Devuelve (emparejadas, discrepancias, sin_pareja)."""
    por_texto = {_normalizar(p["pregunta"]): p for p in preguntas_a}
    emparejadas, discrepancias, sin_pareja = 0, [], []
    for pb in preguntas_b:
        pa = por_texto.get(_normalizar(pb["pregunta"]))
        if not pa:
            sin_pareja.append(pb["numero"])
            continue
        emparejadas += 1
        la, lb = resp_a.get(pa["numero"]), resp_b.get(pb["numero"])
        if la is None or lb is None:
            continue
        if _normalizar(pa["opciones"][la]) != _normalizar(pb["opciones"][lb]):
            discrepancias.append({"a": pa["numero"], "b": pb["numero"], "letra_a": la, "letra_b": lb})
    return emparejadas, discrepancias, sin_pareja


def clave_pregunta(examen, numero):
    """Clave estable de una pregunta: convocatoria|examen|ejercicio|numero
    (p. ej. pjc_64_2024|ordinario|1|7). La usan los ficheros de temas,
    explicaciones y vigencia."""
    return f"{_slug(examen['convocatoria'])}|{examen['examen']}|{examen['ejercicio']}|{numero}"


def _slug(texto):
    return re.sub(r"[^a-z0-9]+", "_", _normalizar(texto)).strip("_")


def cuerpo_de_fila(fila):
    """gestion | tramitacion | auxilio, a partir de la primera palabra del cuerpo del índice."""
    primera = unicodedata.normalize("NFKD", fila["cuerpo"].split()[0].lower())
    return "".join(ch for ch in primera if not unicodedata.combining(ch))


def unir_plantillas(filas):
    """Índices de Tramitación: la plantilla va en una fila aparte (ejercicio «T») y cubre los tres ejercicios del
    modelo (numeración continua 1-104, 105-116, 117-140…). Copia esa plantilla en las filas de cada ejercicio.
    Si solo existe la provisional (todavía no hay definitiva) se usa y se avisa en `notas`."""
    plantillas = {}
    for f in filas:
        if f["ejercicio"] == "T":
            ruta = f["plantilla_definitiva"] or f.get("plantilla_provisional", "")
            if " | " in ruta:
                ruta = ruta.split(" | ")[-1].strip()  # la «rectificada» es la última y manda
            if ruta:
                plantillas[(f["convocatoria"], f["examen"], f["modelo"])] = (ruta, not f["plantilla_definitiva"])
    nuevas = []
    for f in filas:
        if f["ejercicio"] in ("T", "AD"):
            continue
        if not f["plantilla_definitiva"] and f["cuadernillo"]:
            hallada = plantillas.get((f["convocatoria"], f["examen"], f["modelo"]))
            if hallada:
                f = dict(f)
                f["plantilla_definitiva"] = hallada[0]
                if hallada[1]:
                    f["notas"] = (f["notas"] + "; " if f["notas"] else "") + "PLANTILLA PROVISIONAL (aún no hay definitiva)"
        nuevas.append(f)
    return nuevas


def procesar_fila(raiz, fila):
    """Devuelve el dict del examen (modelo A) o None si la fila no es test."""
    if not fila["plantilla_definitiva"] or not fila["cuadernillo"] or " | " in fila["cuadernillo"]:
        return None  # tercer ejercicio (desarrollo), plantilla aún no publicada o cuadernillo no publicado
    cuaderno = parsear_cuadernillo(texto_pdf(os.path.join(raiz, fila["cuadernillo"]), True))
    texto_plantilla = texto_pdf(os.path.join(raiz, fila["plantilla_definitiva"]))
    resp = parsear_plantilla(texto_plantilla)
    reservas_pl = reservas_de_plantilla(texto_plantilla)
    cuerpo_clave = cuerpo_de_fila(fila)
    clave = (cuerpo_clave, fila["convocatoria"].replace("Orden ", ""), fila["examen"], fila["ejercicio"])
    modelo = fila["modelo"] if fila["modelo"] != "-" else ""
    anuladas_acuerdo = ACUERDOS.get(clave, {}).get(modelo or "A", set())

    avisos = []
    preguntas = []
    for p in cuaderno["preguntas"]:
        n = p["numero"]
        letra = resp.get(n)
        anulada = letra is None or n in anuladas_acuerdo
        if len(p["opciones"]) != 4 or any(not v for v in p["opciones"].values()) or not p["pregunta"]:
            avisos.append(f"pregunta {n}: opciones/enunciado incompletos")
        if n not in resp:
            avisos.append(f"pregunta {n}: sin fila en la plantilla")
        if letra is not None and n in anuladas_acuerdo:
            avisos.append(f"pregunta {n}: el acuerdo la anula pero la plantilla trae letra {letra} (se guarda anulada)")
        preguntas.append({
            "numero": n,
            "pregunta": p["pregunta"],
            "opciones": p["opciones"],
            "respuesta_correcta": letra,
            "anulada": anulada,
            "reserva": bool(p["reserva_marcada"]) or n in reservas_pl or (n > 100 and fila["ejercicio"] == "1"),
            "rotulos_raros": p["rotulos_raros"],
            **({"caso": p["caso"]} if p.get("caso") else {}),
        })
    nums = {p["numero"] for p in cuaderno["preguntas"]}
    # la plantilla de Tramitación cubre varios ejercicios: solo se avisa dentro del rango del cuadernillo
    sobran = sorted(n for n in set(resp) - nums if nums and min(nums) <= n <= max(nums))
    if sobran:
        avisos.append(f"plantilla con números sin pregunta: {sobran}")

    return {
        "cuerpo": fila["cuerpo"],
        "convocatoria": fila["convocatoria"].replace("Orden ", ""),
        "examen": fila["examen"],
        "ejercicio": fila["ejercicio"],
        "modelo": modelo,
        "notas": fila["notas"],
        "enunciado_caso": cuaderno["enunciado_caso"],
        **({"casos": cuaderno["casos"]} if cuaderno["casos"] else {}),
        "preguntas": preguntas,
        "avisos": avisos,
        "_clave": clave,
    }


def extraer(raiz, salida=None, resumen=True, solo=None):
    ruta_indice = next(
        os.path.join(raiz, f) for f in sorted(os.listdir(raiz)) if f.startswith("indice") and f.endswith(".csv")
    )
    with open(ruta_indice, encoding="utf-8") as f:
        filas = list(csv.DictReader(f))
    filas = unir_plantillas(filas)
    if solo:
        filas = [f for f in filas if re.search(solo, f["convocatoria"])]

    resultados = []
    modelos_b = {}
    for fila in filas:
        if fila["modelo"] == "B":
            modelos_b[(fila["convocatoria"], fila["examen"], fila["ejercicio"])] = fila
            continue
        r = procesar_fila(raiz, fila)
        if r is None:
            continue
        resultados.append((fila, r))

    for fila, r in resultados:
        fb = modelos_b.get((fila["convocatoria"], fila["examen"], fila["ejercicio"]))
        if not fb:
            continue
        cb = parsear_cuadernillo(texto_pdf(os.path.join(raiz, fb["cuadernillo"]), True))
        rb = parsear_plantilla(texto_pdf(os.path.join(raiz, fb["plantilla_definitiva"])))
        ra = {p["numero"]: p["respuesta_correcta"] for p in r["preguntas"]}
        ok, disc, sin = comprobar_modelo_b(r["preguntas"], ra, cb["preguntas"], rb)
        r["comprobacion_modelo_b"] = {"emparejadas": ok, "discrepancias": disc, "sin_pareja": sin}

    if resumen:
        for _fila, r in resultados:
            total = len(r["preguntas"])
            anuladas = [p["numero"] for p in r["preguntas"] if p["anulada"]]
            reservas = [p["numero"] for p in r["preguntas"] if p["reserva"]]
            cb = r.get("comprobacion_modelo_b")
            print(f"{r['convocatoria']} {r['examen']} ej{r['ejercicio']} modelo {r['modelo'] or '-'}: "
                  f"{total} preguntas, anuladas {anuladas}, reserva {reservas}"
                  + (f", B: {cb['emparejadas']} emparejadas, {len(cb['discrepancias'])} discrepancias, "
                     f"{len(cb['sin_pareja'])} sin pareja" if cb else ""))
            for a in r["avisos"]:
                print("    AVISO:", a)
    if salida:
        os.makedirs(salida, exist_ok=True)
        for _fila, r in resultados:
            nombre = f"justicia_{_slug(r['cuerpo'].split()[0])}_{_slug(r['convocatoria'])}_{r['examen']}_ej{r['ejercicio']}.json"
            r = dict(r)
            r.pop("_clave", None)
            with open(os.path.join(salida, nombre), "w", encoding="utf-8") as f:
                json.dump(r, f, ensure_ascii=False, indent=1)
    return [r for _f, r in resultados]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("raiz")
    ap.add_argument("--salida")
    ap.add_argument("--solo", help="expresión regular sobre la convocatoria (p. ej. 'PJC')")
    args = ap.parse_args()
    if not os.path.isdir(args.raiz):
        sys.exit(f"No existe {args.raiz}")
    extraer(args.raiz, args.salida, solo=args.solo)
