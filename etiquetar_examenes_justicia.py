"""Asigna `tema_id` (bloque_XX-tema_XX) a las preguntas de exámenes oficiales de
Justicia a partir de la norma y el artículo que citan, usando las mismas
especificaciones que cargaron el temario (especificaciones_temario/justicia_*.py:
cada tema = norma + rangos de artículos). Es determinista y de LECTURA: devuelve
un diccionario {numero: {"tema": "bloque_XX-tema_XX"|None, "motivo": str}}.

Las preguntas que no citan norma+artículo (o cuya cita no cae en ningún tema)
quedan sin tema para revisarlas aparte (a mano o con clasificación asistida);
nunca se adivina en silencio.
"""
import re
import unicodedata

from especificaciones_temario import justicia_comun as c

# (patrón del nombre de la norma en el texto, id BOE de la norma)
ALIAS_NORMAS = [
    (r"\bLECrim\b|Enjuiciamiento Criminal|Ley de Enjuiciamiento Criminal", c.LECRIM[0]),
    (r"\bLEC\b|Ley 1/2000|Enjuiciamiento Civil", c.LEC[0]),
    (r"\bLOPJ\b|Ley Org[aá]nica 6/1985|Ley Org[aá]nica del Poder Judicial", c.LOPJ[0]),
    (r"\bLJCA\b|Ley 29/1998|Jurisdicci[oó]n Contencioso", c.LJCA[0]),
    (r"\bLRJS\b|Ley 36/2011|Jurisdicci[oó]n Social", c.LRJS[0]),
    (r"Ley 20/2011|Registro Civil", c.LRC[0]),
    (r"Ley 15/2015|Jurisdicci[oó]n Voluntaria", c.LJV[0]),
    (r"Texto Refundido de la Ley Concursal|Ley Concursal|Real Decreto Legislativo 1/2020", c.CONC[0]),
    (r"Ley Org[aá]nica 5/1995|Tribunal del Jurado", c.JURADO[0]),
    (r"Ley Org[aá]nica 5/2000|responsabilidad penal de los menores", c.MENORES[0]),
    (r"Ley Org[aá]nica 1/2004|Violencia de G[eé]nero", c.LO1_2004[0]),
    (r"Ley Org[aá]nica 3/2007|igualdad efectiva", c.LO3_2007[0]),
    (r"Ley 50/1997|Ley del Gobierno", c.LGOB[0]),
    (r"Ley 40/2015", c.LRJSP_[0]),
    (r"Ley 7/1985|Bases del R[eé]gimen Local", c.LBRL_[0]),
    (r"Constituci[oó]n Espa[nñ]ola|\bCE\b|\bConstituci[oó]n\b", c.CE[0]),
    (r"Ley 50/1981|Estatuto Org[aá]nico del Ministerio Fiscal", c.EOMF[0]),
    (r"Ley 1/1996|Asistencia Jur[ií]dica Gratuita", c.JGRATUITA[0]),
    (r"Ley Org[aá]nica 5/2024|Derecho de Defensa", c.DEFENSA[0]),
    (r"Ley Org[aá]nica 1/2025", c.LO1_2025[0]),
]
_ARTICULO = re.compile(r"art[ií]culos?\.?\s*(\d{1,4})", re.IGNORECASE)


def _rangos(fuente):
    arts = fuente.get("articulos", "todos")
    if arts == "todos":
        return None
    salida = []
    for a in arts:
        salida.append((a, a) if isinstance(a, int) else (a[0], a[1]))
    return salida


def indice_temas(lista, bloques):
    """[(numero_oficial, tema_id, norma_boe_id, rangos|None)] de un cuerpo."""
    filas = []
    for b, (_titulo, ini, fin) in enumerate(bloques, 1):
        for n in range(ini, fin + 1):
            topico = c.TOPICOS[lista[n - 1]]
            tid = f"bloque_{b:02d}-tema_{n - ini + 1:02d}"
            for fu in topico.get("fuentes", []):
                filas.append((n, tid, fu["boe_id"], _rangos(fu)))
    return filas


def _norma_id(texto):
    """Normas citadas en el texto, en orden de aparición: [(posicion, id)]."""
    citas = []
    for patron, boe in ALIAS_NORMAS:
        for m in re.finditer(patron, texto):
            citas.append((m.start(), boe))
    return sorted(citas)


def etiquetar_pregunta(texto, filas):
    """Devuelve (tema_id|None, motivo). Toma la primera cita «artículo N» y la
    norma más cercana (por detrás o por delante); busca el tema que contiene ese
    artículo de esa norma."""
    normas = _norma_id(texto)
    arts = [(m.start(), int(m.group(1))) for m in _ARTICULO.finditer(texto)]
    if not normas:
        return None, "sin norma citada"
    if not arts:
        return None, "sin artículo citado"
    pos_art, num = arts[0]
    # norma más próxima al artículo
    pos_norma, boe = min(normas, key=lambda x: abs(x[0] - pos_art))
    candidatos = [f for f in filas if f[2] == boe and (f[3] is None or any(a <= num <= b for a, b in f[3]))]
    especificos = [f for f in candidatos if f[3] is not None]
    elegidos = especificos or candidatos
    if not elegidos:
        return None, f"art. {num} de {boe} fuera de los rangos del temario"
    temas = sorted({f[1] for f in elegidos})
    return temas[0], f"art. {num} {boe}" + (f" (también {temas[1:]})" if len(temas) > 1 else "")


def etiquetar_examen(preguntas, filas):
    resultado = {}
    for p in preguntas:
        texto = p["pregunta"] + " " + " ".join(p["opciones"].values())
        # El enunciado manda: se busca primero la cita en la pregunta.
        tema, motivo = etiquetar_pregunta(p["pregunta"], filas)
        if tema is None:
            tema, motivo2 = etiquetar_pregunta(texto, filas)
            motivo = motivo2 if tema else motivo
        resultado[p["numero"]] = {"tema": tema, "motivo": motivo}
    return resultado


# ---------------------------------------------------------------------------
# Clasificación asistida de las preguntas sin cita explícita
# ---------------------------------------------------------------------------
def _titulos_cuerpo(clave, lista, bloques):
    enun = c.PROGRAMA[clave]
    filas = []
    for b, (_t, ini, fin) in enumerate(bloques, 1):
        for n in range(ini, fin + 1):
            filas.append((f"bloque_{b:02d}-tema_{n - ini + 1:02d}", n, enun[n - 1]))
    return filas


def clasificar_con_ia(pregunta, titulos, llamar):
    """Devuelve (tema_id|None, confianza 1-3). `llamar` = call_deepseek_api."""
    indice = "\n".join(f"{tid}: {t[:170]}" for tid, _n, t in titulos)
    opciones = "\n".join(f"{k}) {v}" for k, v in pregunta["opciones"].items())
    prompt = (
        "Eres preparador de oposiciones de la Administración de Justicia. Asigna esta pregunta de examen oficial "
        "al tema del programa oficial al que pertenece (el que desarrolla la norma y la materia de la pregunta).\n\n"
        f"TEMAS:\n{indice}\n\nPREGUNTA {pregunta['numero']}: {pregunta['pregunta']}\n{opciones}\n\n"
        'Responde SOLO con JSON: {"tema": "bloque_XX-tema_XX", "confianza": 1|2|3} (3 = seguro, 1 = dudoso).'
    )
    bruto = llamar(messages=[{"role": "user", "content": prompt}], temperature=0.0, max_tokens=60,
                   response_format_json=True)
    import json
    try:
        d = json.loads(bruto)
        tema = d.get("tema")
        if tema not in {t[0] for t in titulos}:
            return None, 0
        return tema, int(d.get("confianza", 1))
    except (TypeError, ValueError, AttributeError):
        return None, 0


def _main():
    import argparse
    import glob
    import json
    import os
    from concurrent.futures import ThreadPoolExecutor

    from extraer_examenes_justicia import clave_pregunta

    ap = argparse.ArgumentParser()
    ap.add_argument("--datos", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos_examenes", "justicia"))
    ap.add_argument("--cuerpo", default="gestion", choices=["gestion", "tramitacion", "auxilio"])
    ap.add_argument("--ia", action="store_true", help="clasifica con IA las preguntas sin cita")
    ap.add_argument("--tabla", action="store_true", help="imprime clave | tema | origen | pregunta para revisión")
    ap.add_argument("--salida", help="fichero JSON de salida {clave: {tema, origen, confianza}}")
    args = ap.parse_args()

    clave, lista, bloques = {
        "gestion": ("GESTION", c.GESTION, c.BLOQUES_GESTION),
        "tramitacion": ("TRAMITACION", c.TRAMITACION, c.BLOQUES_TRAMITACION),
        "auxilio": ("AUXILIO", c.AUXILIO, c.BLOQUES_AUXILIO),
    }[args.cuerpo]
    filas = indice_temas(lista, bloques)
    titulos = _titulos_cuerpo(clave, lista, bloques)
    nombres = {t[0]: t[2] for t in titulos}
    llamar = None
    if args.ia:
        from deepseek_utils import call_deepseek_api
        llamar = call_deepseek_api

    tareas, resultado, textos = [], {}, {}
    for ruta in sorted(glob.glob(os.path.join(args.datos, f"justicia_{args.cuerpo}_*.json"))):
        with open(ruta, encoding="utf-8") as fh:
            ex = json.load(fh)
        if ex.get("ejercicio") not in ("1", "AD", "3"):
            continue  # los casos prácticos (2.º ejercicio) no entran en el Test Oficial
        ofimatica = ex.get("ejercicio") == "3"  # Tramitación: test de ofimática (Windows y Microsoft 365)
        det = ({p["numero"]: {"tema": None, "motivo": "-"} for p in ex["preguntas"]} if ofimatica
               else etiquetar_examen([p for p in ex["preguntas"] if not p["anulada"]], filas))
        for p in ex["preguntas"]:
            if p["anulada"]:
                continue
            k = clave_pregunta(ex, p["numero"])
            textos[k] = p["pregunta"]
            d = det[p["numero"]]
            if d["tema"]:
                resultado[k] = {"tema": d["tema"], "origen": "cita", "detalle": d["motivo"]}
            else:
                tareas.append((k, p, ofimatica))
    if llamar:
        titulos_ofimatica = [t for t in titulos if re.search(r"Windows|Word|Outlook|Internet|Excel|Access|ofim", t[2], re.I)]

        def _clasif(item):
            k, p, ofimatica = item
            tema, conf = clasificar_con_ia(p, titulos_ofimatica if ofimatica else titulos, llamar)
            return k, tema, conf
        with ThreadPoolExecutor(max_workers=8) as pool:
            for k, tema, conf in pool.map(_clasif, tareas):
                resultado[k] = {"tema": tema, "origen": "ia", "confianza": conf}
    sin = [k for k, _, _o in tareas if k not in resultado]
    print(f"preguntas con cita: {sum(1 for v in resultado.values() if v['origen'] == 'cita')}, "
          f"clasificadas con IA: {sum(1 for v in resultado.values() if v['origen'] == 'ia')}, sin tema: {len(sin)}")
    if args.tabla:
        for k in sorted(textos, key=lambda x: (x.rsplit("|", 1)[0], int(x.rsplit("|", 1)[1]))):
            r = resultado.get(k, {"tema": None, "origen": "-"})
            print(f"{k} | {r['tema']} | {r['origen']}{r.get('confianza', '')} | {textos[k][:105]}")
    if args.salida:
        with open(args.salida, "w", encoding="utf-8") as fh:
            json.dump(resultado, fh, ensure_ascii=False, indent=0, sort_keys=True)
    return resultado, nombres


if __name__ == "__main__":
    _main()
