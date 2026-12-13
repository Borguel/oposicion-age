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
    ("PJC/64/2024", "ordinario", "1"): {"A": {7, 75}, "B": {8, 68}},
    ("PJC/1437/2024", "ordinario", "1"): {"A": {9, 79, 98, 103}, "B": {82, 52, 71, 103}},
    ("PJC/1549/2025", "ordinario", "1"): {"A": {27}, "B": {28}},
}

# Correcciones de plantilla indicadas en el acuerdo (pregunta A / pregunta B).
# Solo documentan lo que el acuerdo dice haber corregido; manda la plantilla
# definitiva.
CORRECCIONES_PLANTILLA = {
    ("PJC/64/2024", "ordinario", "1"): {"A": {34, 76}, "B": {27, 69}},
}

_PAGINA = re.compile(r"^\s*P[aá]gina\s*\d+\s*de\s*\d+.*$", re.IGNORECASE)
_OPCION = re.compile(r"^([a-hA-H])\)\s*(.*)$")
_INICIO_PREGUNTA = re.compile(r"^(\d{1,3})(?:\s*(?:\.-|\.|-|\)|,)\s*|\s+|(?=[^\d\s.,\-)]))(.*)$|^(\d{1,3})\s*[.,\-)]*$")
_RESERVA = re.compile(r"^RESERVA\.?$", re.IGNORECASE)


# Los cuadernillos oficiales llevan espacios "falsos" dentro de algunas
# palabras («hubier a», «Mini sterio», «recurso s»): son glifos de espacio de
# anchura menor que la normal (0,15-0,24 del cuerpo de letra frente a 0,28).
UMBRAL_ESPACIO_FALSO = 0.26


def texto_pdf(ruta, quitar_espacios_falsos=False):
    with fitz.open(ruta) as doc:
        if not quitar_espacios_falsos:
            return "\n".join(p.get_text() for p in doc)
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
        return "\n".join(lineas)


def _limpiar(texto):
    texto = unicodedata.normalize("NFC", texto)
    texto = texto.replace(" ", " ").replace("​", "")
    texto = re.sub(r"[ \t]+", " ", texto)
    return texto.strip()


def _lineas_cuadernillo(texto):
    lineas = []
    for linea in texto.splitlines():
        if _PAGINA.match(linea):
            continue
        linea = _limpiar(linea)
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


def _encontrar_inicio(lineas, desde=0):
    """Índice de la primera línea que abre una pregunta: «N.», «N.-» o «N »
    seguida, en las 10 líneas siguientes, de «a)». Devuelve (indice, numero)."""
    for i in range(desde, len(lineas)):
        numero, resto = _num_y_resto(lineas[i])
        if numero is None:
            continue
        if any(_OPCION.match(x) for x in lineas[i + 1:i + 10]):
            # En un cuadernillo normal arranca en 1; en un caso, en >= 100.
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
    enunciado = unir(lineas[:inicio]) or None

    preguntas = []
    actual = None
    esperado = primero
    en_reserva = False
    for linea in lineas[inicio:]:
        if _RESERVA.match(linea):
            en_reserva = True
            continue
        numero, resto = _num_y_resto(linea)
        if numero == esperado and (actual is None or len(actual["opciones_partes"]) >= 4):
            if actual:
                preguntas.append(actual)
            actual = {"numero": esperado, "enun_partes": [], "opciones_partes": {}, "_ultima": None,
                      "reserva_marcada": en_reserva}
            esperado += 1
            if resto:
                _consumir(actual, resto)
            continue
        if actual is None:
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
        })
    return {"enunciado_caso": enunciado, "preguntas": salida}


def _consumir(actual, linea):
    m = _OPCION.match(linea)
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


_NUM = re.compile(r"^N[ºo°]\s*(\d{1,3})$")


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


def procesar_fila(raiz, fila):
    """Devuelve el dict del examen (modelo A) o None si la fila no es test."""
    if not fila["plantilla_definitiva"]:
        return None  # tercer ejercicio (desarrollo) o plantilla aún no publicada
    cuaderno = parsear_cuadernillo(texto_pdf(os.path.join(raiz, fila["cuadernillo"]), True))
    resp = parsear_plantilla(texto_pdf(os.path.join(raiz, fila["plantilla_definitiva"])))
    clave = (fila["convocatoria"].replace("Orden ", ""), fila["examen"], fila["ejercicio"])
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
            "reserva": bool(p["reserva_marcada"]) or (n > 100 and fila["ejercicio"] == "1"),
            "rotulos_raros": p["rotulos_raros"],
        })
    sobran = sorted(set(resp) - {p["numero"] for p in cuaderno["preguntas"]})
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
        "preguntas": preguntas,
        "avisos": avisos,
        "_clave": clave,
    }


def extraer(raiz, salida=None, resumen=True):
    ruta_indice = next(
        os.path.join(raiz, f) for f in sorted(os.listdir(raiz)) if f.startswith("indice") and f.endswith(".csv")
    )
    with open(ruta_indice, encoding="utf-8") as f:
        filas = list(csv.DictReader(f))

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
    args = ap.parse_args()
    if not os.path.isdir(args.raiz):
        sys.exit(f"No existe {args.raiz}")
    extraer(args.raiz, args.salida)
