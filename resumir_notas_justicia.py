"""Resume, SIN datos personales, las listas oficiales de aptos y no aptos de un proceso de Justicia.

El Ministerio publica, por ámbito territorial, una relación de aptos con DNI parcial, nombre y nota, y un listado
anonimizado de no aptos. Aquí solo se calculan recuentos y estadísticas agregadas: ningún nombre, DNI ni justificante
sale de este script ni se guarda en el repositorio (los PDF se leen de un directorio local y se descartan).

USO: python resumir_notas_justicia.py DIRECTORIO_PDF [PLAZAS_JSON]
  DIRECTORIO_PDF contiene los PDF «<ÁMBITO> - EJERCICIO 1/2», «NO APTOS - EJERCICIO 1/2».
  PLAZAS_JSON (opcional): {"Ámbito": [plazas_generales, plazas_reserva]} para estimar la nota de corte orientativa.
Escribe en pantalla un JSON con las cifras agregadas.
"""
import glob
import json
import os
import re
import statistics
import subprocess  # nosec B404 (pdftotext, argumentos fijos y rutas locales)
import sys

_FILA_APTO = re.compile(r"^\s*(\*{3}\w+\*{2})\s+(.+?)\s{2,}(\d+)\s+(\d+)\s+(\d+)\s+(\d+(?:,\d+)?)\s*$")
_FILA_NO_APTO = re.compile(r"^\s*\d{12,}\s+.+?\s{2,}(\d+)\s+(\d+)\s+(\d+)\s+(-?\d+(?:,\d+)?)\s*$")
_CABECERA_AMBITO = re.compile(r"ÁMBITO:\s*(.+?)\s*-\s*(SISTEMA GENERAL|RESERVA DISCAPACITADOS)", re.IGNORECASE)

TRAMOS_EJ1 = [(30, 35), (35, 40), (40, 45), (45, 50), (50, 60.01)]
TRAMOS_EJ2 = [(20, 25), (25, 30), (30, 35), (35, 40.01)]


def a_numero(texto):
    """Nota con coma decimal; en los no aptos puede ser negativa (errores restan)."""
    return float(texto.replace(",", "."))


def parsear_aptos(texto):
    """[(ambito, cupo, clave_union, nota)] de una relación de aptos. clave_union solo vive en memoria."""
    salida, ambito, cupo = [], None, None
    for linea in texto.split("\n"):
        m = _CABECERA_AMBITO.search(linea)
        if m:
            ambito = m.group(1).strip().upper()
            cupo = "reserva" if m.group(2).upper().startswith("RESERVA") else "general"
            continue
        m = _FILA_APTO.match(linea)
        if m and ambito:
            salida.append((ambito, cupo, (ambito, cupo, m.group(1), m.group(2).strip()), a_numero(m.group(6))))
    return salida


def parsear_no_aptos(texto):
    """Notas de los no aptos (listado anonimizado)."""
    return [a_numero(m.group(4)) for m in (_FILA_NO_APTO.match(linea) for linea in texto.split("\n")) if m]


def texto_pdf(ruta):
    return subprocess.run(["pdftotext", "-layout", ruta, "-"], capture_output=True, text=True, check=True).stdout  # nosec B603 B607


def tramos(notas, limites):
    return {f"{a}-{int(b)}": sum(1 for n in notas if a <= n < b) for a, b in limites}


def estadisticas(notas, limites):
    if not notas:
        return {}
    return {
        "aptos": len(notas), "minima": min(notas), "mediana": statistics.median(notas),
        "media": round(statistics.mean(notas), 2), "maxima": max(notas), "tramos": tramos(notas, limites),
    }


def nota_puesto(notas_totales, puesto):
    """Nota total del aspirante que ocuparía el puesto indicado; None si hay menos aptos que plazas o muy pocos."""
    if puesto <= 0 or len(notas_totales) < max(puesto, 5):
        return None
    return sorted(notas_totales, reverse=True)[puesto - 1]


def resumir(directorio, plazas=None):
    plazas = plazas or {}
    por_ej = {"1": {}, "2": {}}
    no_aptos = {"1": [], "2": []}
    for ruta in glob.glob(os.path.join(directorio, "*.pdf")):
        nombre = os.path.basename(ruta).upper()
        m = re.search(r"EJERCICIO[_ ]+([12])", nombre)
        if not m:
            continue
        ej = m.group(1)
        texto = texto_pdf(ruta)
        if "NO_APTOS" in nombre or "NO APTOS" in nombre:
            no_aptos[ej] += parsear_no_aptos(texto)
        else:
            for _ambito, _cupo, clave, nota in parsear_aptos(texto):
                por_ej[ej][clave] = nota
    ambitos = sorted({(k[0], k[1]) for k in por_ej["1"]} | {(k[0], k[1]) for k in por_ej["2"]})
    filas = []
    for ambito, cupo in ambitos:
        a1 = {k: v for k, v in por_ej["1"].items() if k[:2] == (ambito, cupo)}
        a2 = {k: v for k, v in por_ej["2"].items() if k[:2] == (ambito, cupo)}
        totales = [a1[k] + a2[k] for k in a2 if k in a1]
        general, reserva = plazas.get(ambito, [None, None])
        n_plazas = general if cupo == "general" else reserva
        filas.append({
            "ambito": ambito, "cupo": cupo, "aptos1": len(a1), "aptos2": len(a2), "aptos_ambos": len(totales),
            "plazas": n_plazas, "corte_orientativo": nota_puesto(totales, n_plazas or 0),
        })
    todos1 = list(por_ej["1"].values())
    todos2 = list(por_ej["2"].values())
    totales = [por_ej["1"][k] + por_ej["2"][k] for k in por_ej["2"] if k in por_ej["1"]]
    return {
        "ej1": {**estadisticas(todos1, TRAMOS_EJ1), "no_aptos": len(no_aptos["1"]), "calificados": len(todos1) + len(no_aptos["1"])},
        "ej2": {**estadisticas(todos2, TRAMOS_EJ2), "no_aptos": len(no_aptos["2"]), "calificados": len(todos2) + len(no_aptos["2"])},
        "aptos_ambos": len(totales),
        "total": estadisticas(totales, [(50, 60), (60, 70), (70, 80), (80, 90), (90, 100.01)]),
        "ambitos": filas,
    }


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 1
    plazas = {}
    if len(argv) > 2:
        with open(argv[2], encoding="utf-8") as f:
            plazas = json.load(f)
    print(json.dumps(resumir(argv[1], plazas), ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
