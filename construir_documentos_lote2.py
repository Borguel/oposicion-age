"""Convierte los PDF oficiales de Justicia que NO están en la legislación consolidada del BOE en los JSON de
fichas «propias» que carga `reemplazar_temario.py` (ver `especificaciones_temario/contenido_justicia_documentos.py`).

Fuentes (descargadas por el dueño de BOE y EUR-Lex, texto íntegro): Instrucción 2/2003 del CGPJ (BOE-A-2003-4900),
Instrucción 1/2018 del CGPJ (BOE-A-2018-16846) y los Reglamentos (CE) 1896/2006, (CE) 805/2004 y (UE) 1215/2012
(versión consolidada de EUR-Lex). Se limpia solo la maquetación (cabeceras, pies, saltos de línea del PDF); las
palabras del texto oficial no se tocan.

Uso: python construir_documentos_lote2.py <carpeta_con_los_pdf>   (requiere `pdftotext`, de poppler-utils)."""
import json
import os
import re
import subprocess  # nosec B404
import sys

AQUI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "especificaciones_temario")
ORDINALES = ("Primero", "Segundo", "Tercero", "Cuarto", "Quinto", "Sexto", "Séptimo", "Octavo", "Noveno", "Décimo",
             "Undécimo", "Duodécimo", "Decimotercero", "Decimocuarto", "Decimoquinto", "Decimosexto", "Decimoséptimo",
             "Decimoctavo", "Decimonoveno", "Vigésimo")
MAX_FICHA = 9000  # caracteres por ficha (se corta siempre entre artículos/apartados)


def texto_pdf(ruta):
    r = subprocess.run(["pdftotext", ruta, "-"], capture_output=True, text=True, check=True)  # nosec B603 B607
    # guion opcional (U+00AD) de fin de línea: la palabra continúa en la línea siguiente sin espacio
    return re.sub("\u00ad\\s*\\n\\s*", "", r.stdout).replace("\x0c", "\n")


def _parrafos(lineas):
    """Une las líneas partidas por la maquetación del PDF en párrafos."""
    out, actual, hubo_blanco = [], "", False
    for ln in lineas:
        ln = ln.strip()
        if not ln:
            hubo_blanco = True
            continue
        if hubo_blanco and actual:
            sigue = (not re.match(r"^(\d+\.|[a-z]\))$", actual) and (actual.endswith((".", ":", ";", "?", "!", "»", ")"))
                                                                          or ln[:1].isupper() or ln[:1].isdigit()))
            if sigue:
                out.append(actual)
                actual = ""
        hubo_blanco = False
        nuevo = bool(re.match(r"^(\(\d+\)|\d+\.\d*\.?(\s|$)|[a-z]\)(\s|$)|[ivx]+\)\s|[–—-]\s|Artículo\s|CAPÍTULO|SECCIÓN|"
                              + "|".join(ORDINALES) + r"|TÍTULO)", ln))
        if actual and (nuevo or (actual.endswith((".", ":", ";")) and re.match(r"^[A-ZÁÉÍÓÚ0-9«(]", ln) and len(actual) < 80)):
            out.append(actual)
            actual = ""
        if actual.endswith("-") and ln[:1].islower():
            actual = actual[:-1] + ln
        else:
            actual = (actual + " " + ln).strip()
    if actual:
        out.append(actual)
    return out


def _cortar(titulo_base, bloques, sufijo="parte"):
    """bloques = [(encabezado, texto)] -> fichas de a lo sumo MAX_FICHA caracteres, cortando entre bloques."""
    fichas, cur, cur_h = [], [], []
    expandidos = []
    for h, t in bloques:
        if len(t) <= MAX_FICHA:
            expandidos.append((h, t))
            continue
        trozos, acum = [], ""
        for par in t.split("\n\n"):
            if acum and len(acum) + len(par) > MAX_FICHA:
                trozos.append(acum)
                acum = ""
            acum = (acum + "\n\n" + par) if acum else par
        if acum:
            trozos.append(acum)
        for n, tr in enumerate(trozos, 1):
            expandidos.append((f"{h} ({n}/{len(trozos)})", tr))
    for h, t in expandidos:
        if cur and sum(len(x) for x in cur) + len(t) > MAX_FICHA:
            fichas.append((cur_h, cur))
            cur, cur_h = [], []
        cur.append(t)
        cur_h.append(h)
    if cur:
        fichas.append((cur_h, cur))
    res = []
    for i, (hs, ts) in enumerate(fichas, 1):
        rango = hs[0] if len(hs) == 1 else f"{hs[0]} a {hs[-1]}"
        res.append({"titulo": f"{titulo_base}. {rango}", "texto": "\n\n".join(ts)})
    return res


def instruccion_2_2003(ruta):
    txt = texto_pdf(ruta)
    lineas = []
    for ln in txt.splitlines():
        if re.match(r"^(BOE núm\. 59|Lunes 10 marzo 2003|III\.|Otras disposiciones|CONSEJO GENERAL|DEL PODER JUDICIAL|4900|94\d\d)$", ln.strip()):
            continue
        lineas.append(ln)
    ps = _parrafos(lineas)
    # el cuerpo empieza en el título «INSTRUCCIÓN 2/2003…»
    i0 = next(i for i, p in enumerate(ps) if p.startswith("INSTRUCCIÓN 2/2003"))
    ps = ps[i0:]
    k = next(i for i, p in enumerate(ps) if "HERNANDO SANTIAGO" in p)
    ps = ps[:k] + [ps[k][: ps[k].index("HERNANDO SANTIAGO") + len("HERNANDO SANTIAGO")]]
    bloques, actual, enc = [], [], "Preámbulo"
    ordinales = ORDINALES
    for p in ps:
        m = re.match(r"^(" + "|".join(ordinales) + r")\.", p)
        if m and actual:
            bloques.append((enc, "\n\n".join(actual)))
            actual, enc = [], m.group(1)
        elif m:
            enc = m.group(1)
        actual.append(p)
    bloques.append((enc, "\n\n".join(actual)))
    return _cortar("Instrucción 2/2003 del CGPJ (Código de conducta informático)", bloques)


def instruccion_1_2018(ruta):
    txt = texto_pdf(ruta)
    lineas = []
    for ln in txt.splitlines():
        s = ln.strip()
        if re.match(r"^(BOLETÍN OFICIAL DEL ESTADO|Núm\. 297|Lunes 10 de diciembre de 2018|Sec\. I\. Pág\. \d+|cve: .*|Verificable en .*|"
                    r"I\. DISPOSICIONES GENERALES|CONSEJO GENERAL DEL PODER JUDICIAL)$", s):
            continue
        lineas.append(ln)
    ps = _parrafos(lineas)
    k = next(i for i, p in enumerate(ps) if "Madrid, 22 de noviembre de 2018" in p)
    ps = ps[: k + 1]
    ps[-1] = ps[-1][: ps[-1].index("Carlos Lesmes Serrano.") + len("Carlos Lesmes Serrano.")]
    bloques, actual, enc = [], [], "Preámbulo"
    ordinales = ORDINALES
    for p in ps:
        m = re.match(r"^(" + "|".join(ordinales) + r")\.", p)
        if m and actual:
            bloques.append((enc, "\n\n".join(actual)))
            actual, enc = [], m.group(1)
        elif m:
            enc = m.group(1)
        actual.append(p)
    bloques.append((enc, "\n\n".join(actual)))
    return _cortar("Instrucción 1/2018 del CGPJ (obligatoriedad de medios informáticos para Jueces y Magistrados)", bloques)


def reglamento_ue(ruta, titulo_base):
    txt = texto_pdf(ruta)
    lineas = []
    for ln in txt.splitlines():
        s = ln.strip().replace("\u00ad", "")
        if re.match(r"^\d{5}[RL]\d+\s+—\s+ES\s+—", s):  # pie de la versión consolidada
            continue
        s = re.sub(r"[▼►◄]\s*[A-Z]\d*", "", s).strip()
        if re.match(r"^_{5,}$", s):
            continue
        s = s.replace("◄", "").strip()
        lineas.append(s)
    # empieza en «Artículo 1» del articulado (tras los considerandos) y termina en «ANEXO»
    idx = [i for i, ln in enumerate(lineas) if re.match(r"^Artículo 1$", ln)]
    ini = idx[0]
    fin = next((i for i in range(ini, len(lineas)) if re.match(r"^ANEXO\s+I\b", lineas[i])), len(lineas))
    cuerpo = lineas[ini:fin]
    # «Artículo N» y su rúbrica (línea siguiente) forman un solo párrafo de encabezado
    unidas, i = [], 0
    while i < len(cuerpo):
        if re.match(r"^Artículo \d+( (bis|ter|quater))?$", cuerpo[i]) and i + 1 < len(cuerpo) and cuerpo[i + 1]:
            unidas += [cuerpo[i] + ". " + cuerpo[i + 1], ""]
            i += 2
        else:
            unidas.append(cuerpo[i])
            i += 1
    ps = _parrafos(unidas)
    bloques, actual, enc = [], [], None
    for p in ps:
        m = re.match(r"^Artículo (\d+(?: bis| ter| quater)?)\.", p)
        if m:
            if actual:
                bloques.append((enc, "\n\n".join(actual)))
            actual, enc = [p], f"art. {m.group(1)}"
            continue
        if enc:
            actual.append(p)
    if actual:
        bloques.append((enc, "\n\n".join(actual)))
    return _cortar(titulo_base, bloques)


def plan_transparencia(ruta):
    """Plan de Transparencia Judicial (Acuerdo del Consejo de Ministros de 21-10-2005, BOE-A-2005-17951): no tiene
    artículos, así que no se puede cargar como norma consolidada; se divide por sus apartados romanos (I a V)."""
    txt = texto_pdf(ruta)
    lineas = []
    for ln in txt.splitlines():
        s = ln.strip()
        if re.match(r"^(Página \d+|BOLETÍN OFICIAL DEL ESTADO|LEGISLACIÓN CONSOLIDADA|Referencia: BOE-A-2005-17951|"
                    r"TEXTO CONSOLIDADO|Última modificación: .*)$", s):
            continue
        if re.match(r"^(I|II|III|IV|V)\. [A-ZÁÉÍÓÚ][^.]{5,120}$", s):
            lineas += ["", ln, ""]
            continue
        lineas.append(ln)
    ps = _parrafos(lineas)
    bloques, actual, enc = [], [], "Resolución de publicación y preámbulo"
    for p in ps:
        m = re.match(r"^(I|II|III|IV|V)\. ([A-ZÁÉÍÓÚ][^.]{5,120})$", p)
        if m and actual:
            bloques.append((enc, "\n\n".join(actual)))
            actual, enc = [], f"{m.group(1)}. {m.group(2)}"
        elif m:
            enc = f"{m.group(1)}. {m.group(2)}"
        actual.append(p)
    bloques.append((enc, "\n\n".join(actual)))
    return _cortar("Plan de Transparencia Judicial", bloques)


def resolucion_jornada_age(ruta):
    """Resolución de 14-04-2026 (jornada y horarios en la AGE, BOE-A-2026-8287): se divide por sus apartados 1 a 16."""
    txt = texto_pdf(ruta)
    lineas = []
    for ln in txt.splitlines():
        s = ln.strip()
        if re.match(r"^(Página \d+|BOLETÍN OFICIAL DEL ESTADO|LEGISLACIÓN CONSOLIDADA|Referencia: BOE-A-2026-8287|"
                    r"TEXTO CONSOLIDADO|Última modificación: .*)$", s):
            continue
        if re.match(r"^\d{1,2}\. [A-ZÁÉÍÓÚ][^\n]{3,100}\.$", s):
            lineas += ["", ln, ""]
            continue
        lineas.append(ln)
    ps = _parrafos(lineas)
    bloques, actual, enc = [], [], "Preámbulo"
    for p in ps:
        m = re.match(r"^(\d{1,2})\. ([A-ZÁÉÍÓÚ][^\n]{3,100})\.$", p)
        if m and actual:
            bloques.append((enc, "\n\n".join(actual)))
            actual, enc = [], f"{m.group(1)}. {m.group(2)}"
        elif m:
            enc = f"{m.group(1)}. {m.group(2)}"
        actual.append(p)
    bloques.append((enc, "\n\n".join(actual)))
    return _cortar("Resolución de 14-04-2026 sobre jornada y horarios (AGE)", bloques)


INSTRUCCIONES_DGSJFP = [  # (prefijo del PDF, título corto, BOE id, fecha/BOE para la fuente)
    ("INSTRUCCION_DGSJFP_16_09_2021", "Instrucción DGSJFP 16-09-2021 (Registro Civil electrónico, DICIREG)", "BOE-A-2021-15391", "de 16 de septiembre de 2021"),
    ("INSTRUCCION_DGSJFP_03_06_2021", "Instrucción DGSJFP 3-06-2021 (matrimonio ante notario)", "BOE-A-2021-9326", "de 3 de junio de 2021"),
    ("INSTRUCCION_DGSJFP_09_07_2021", "Instrucción DGSJFP 9-07-2021 (intervención del Ministerio Fiscal)", "BOE-A-2021-12124", "de 9 de julio de 2021"),
    ("INSTRUCCION_DGSJFP_25_10_2022", "Instrucción DGSJFP 25-10-2022 (opción a la nacionalidad, Ley de Memoria Democrática)", "BOE-A-2022-17470", "de 25 de octubre de 2022"),
    ("INSTRUCCION_DGSJFP_31_07_2023", "Instrucción DGSJFP 31-07-2023 (nacidos sin vida)", "BOE-A-2023-18146", "de 31 de julio de 2023"),
    ("INSTRUCCION_DGSJFP_23_07_2025", "Instrucción DGSJFP 23-07-2025 (traslado de inscripciones)", "BOE-A-2025-15712", "de 23 de julio de 2025"),
    ("INSTRUCCION_DGSJFP_09_01_2026", "Instrucción DGSJFP 9-01-2026 (oficinas consulares)", "BOE-A-2026-1640", "de 9 de enero de 2026"),
]


def instruccion_dgsjfp(ruta, titulo, boe_id):
    """Instrucción de la Dirección General de Seguridad Jurídica y Fe Pública (texto consolidado del BOE). No tiene
    artículos: se divide por sus apartados romanos (I., II., …) y anexos."""
    txt = texto_pdf(ruta)
    lineas = []
    for ln in txt.splitlines():
        s = ln.strip()
        if re.match(r"^(Página \d+|BOLETÍN OFICIAL DEL ESTADO|LEGISLACIÓN CONSOLIDADA|Referencia: " + boe_id + r"|"
                    r"TEXTO CONSOLIDADO|Última modificación: .*)$", s):
            continue
        if re.match(r"^([IVX]{1,5}\. [A-ZÁÉÍÓÚ][^\n]{3,150}|ANEXO( [IVX]+)?)$", s):
            lineas += ["", ln, ""]
            continue
        lineas.append(ln)
    ps = _parrafos(lineas)
    bloques, actual, enc = [], [], "Preámbulo"
    for p in ps:
        m = re.match(r"^(?:([IVX]{1,5})\. ([A-ZÁÉÍÓÚ][^\n]{3,150})|(ANEXO(?: [IVX]+)?))$", p)
        if m and actual:
            bloques.append((enc, "\n\n".join(actual)))
            actual, enc = [], (f"{m.group(1)}. {m.group(2)}"[:70] if m.group(1) else m.group(3))
        elif m:
            enc = f"{m.group(1)}. {m.group(2)}"[:70] if m.group(1) else m.group(3)
        actual.append(p)
    bloques.append((enc, "\n\n".join(actual)))
    return _cortar(titulo, bloques)


def main(carpeta):
    def pdf(prefijo):
        return os.path.join(carpeta, next(f for f in os.listdir(carpeta) if f.startswith(prefijo)))

    inst = instruccion_2_2003(pdf("INSTRUCCION_2_2003")) + instruccion_1_2018(pdf("INSTRUCCION_1_2018"))
    for f in inst[: 1]:
        pass
    fuentes_inst = [
        ("Instrucción 2/2003", "Instrucción 2/2003, de 26 de febrero, del Pleno del CGPJ (BOE núm. 59, 10-03-2003, BOE-A-2003-4900), texto íntegro"),
        ("Instrucción 1/2018", "Acuerdo de 22-11-2018 de la Comisión Permanente del CGPJ, Instrucción 1/2018 (BOE núm. 297, 10-12-2018, BOE-A-2018-16846), texto íntegro"),
    ]
    for d in inst:
        d["fuente"] = next(f for k, f in fuentes_inst if d["titulo"].startswith(k))
    with open(os.path.join(AQUI, "instrucciones_cgpj_informatica.json"), "w", encoding="utf-8") as fh:
        json.dump(inst, fh, ensure_ascii=False, indent=1)

    plan = plan_transparencia(pdf("PLAN_TRANSPARENCIA"))
    for d in plan:
        d["fuente"] = ("Resolución de 28-10-2005 de la Secretaría de Estado de Justicia (BOE núm. 261, 01-11-2005, BOE-A-2005-17951): "
                       "Acuerdo del Consejo de Ministros de 21-10-2005 por el que se aprueba el Plan de Transparencia Judicial, texto íntegro")
    with open(os.path.join(AQUI, "plan_transparencia_judicial.json"), "w", encoding="utf-8") as fh:
        json.dump(plan, fh, ensure_ascii=False, indent=1)

    jor = resolucion_jornada_age(pdf("RESOLUCION_14_04_2026"))
    for d in jor:
        d["fuente"] = ("Resolución de 14-04-2026 de la Secretaría de Estado de Función Pública (BOE núm. 92, 15-04-2026, "
                       "BOE-A-2026-8287), texto consolidado íntegro")
    with open(os.path.join(AQUI, "resolucion_jornada_age.json"), "w", encoding="utf-8") as fh:
        json.dump(jor, fh, ensure_ascii=False, indent=1)

    dg = []
    for prefijo, titulo, boe_id, fecha in INSTRUCCIONES_DGSJFP:
        fichas = instruccion_dgsjfp(pdf(prefijo), titulo, boe_id)
        for d in fichas:
            d["fuente"] = (f"Instrucción {fecha} de la Dirección General de Seguridad Jurídica y Fe Pública ({boe_id}), "
                           "texto consolidado íntegro del BOE")
        dg += fichas
    with open(os.path.join(AQUI, "instrucciones_dgsjfp.json"), "w", encoding="utf-8") as fh:
        json.dump({p[2]: [d for d in dg if p[1] in d["titulo"]] for p in INSTRUCCIONES_DGSJFP}, fh, ensure_ascii=False, indent=1)

    reg = []
    for prefijo, titulo, fuente in [
        ("REGLAMENTO_CE_1896", "Reglamento (CE) 1896/2006 (proceso monitorio europeo)",
         "Reglamento (CE) n.º 1896/2006 del Parlamento Europeo y del Consejo, de 12-12-2006 (versión consolidada de EUR-Lex, 01-05-2025)"),
        ("REGLAMENTO_CE_805", "Reglamento (CE) 805/2004 (título ejecutivo europeo)",
         "Reglamento (CE) n.º 805/2004 del Parlamento Europeo y del Consejo, de 21-04-2004 (versión consolidada de EUR-Lex)"),
        ("REGLAMENTO_UE_1215", "Reglamento (UE) 1215/2012 (Bruselas I bis)",
         "Reglamento (UE) n.º 1215/2012 del Parlamento Europeo y del Consejo, de 12-12-2012 (versión consolidada de EUR-Lex)"),
    ]:
        fichas = reglamento_ue(pdf(prefijo), titulo)
        for d in fichas:
            d["fuente"] = fuente
        reg.append({"clave": prefijo, "fichas": fichas})
    with open(os.path.join(AQUI, "reglamentos_ue_justicia.json"), "w", encoding="utf-8") as fh:
        json.dump({r["clave"]: r["fichas"] for r in reg}, fh, ensure_ascii=False, indent=1)
    print("instrucciones:", len(inst), "fichas;", {r["clave"]: len(r["fichas"]) for r in reg})


if __name__ == "__main__":
    main(sys.argv[1])
