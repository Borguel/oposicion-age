"""AUDITORÍA de SOLO LECTURA del temario guardado: por tema y norma, compara lo guardado con el texto consolidado VIGENTE del BOE
precepto a precepto (presentes / ausentes / alterados / texto sobrante) y revisa la higiene de cada ficha (vacías, cortas, truncadas, formato roto,
notas del BOE, duplicados). No escribe nada en ningún sitio salvo el informe JSON/Markdown local.

Entrada: la copia legible de la rama `temario-export` (--export DIR) o Firestore (--firestore, con FIREBASE_CREDENTIALS_JSON).
USO:  python auditar_cobertura_temario.py --export DIR [--oposiciones AGE,GACE] [--salida auditoria_cobertura_temario]
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import sys
import time
import unicodedata
from defusedxml import ElementTree as ET  # XML del BOE: sin entidades externas ni expansión de entidades
from collections import defaultdict

import boe_texto
import cargar_temario_gace_iii1 as base

EXCLUIDAS = {"METRO"}  # el dueño pidió revisar todo salvo Metro
UMBRAL_DESFASE = 0.97  # similitud mínima (n-gramas de palabras) para dar un artículo por «igual que el BOE»
MIN_FICHA = 150

_SUFIJO = r"(?:bis|ter|qu[aá]ter|quinquies|sex[t]?ies|septies|octies|nonies|decies|undecies|duodecies)"
# Cabeceras de precepto: SOLO con «Artículo»/«Disposición» en mayúscula inicial y el número seguido de punto (no «artículo 26.1 de la ley…»,
# que es una cita en mitad de una frase que ha caído al principio de línea).
_ART_LINEA = re.compile(rf"(?m)^[ \t]*(?:Art[íi]culo|ART[ÍI]CULO|Art\.?)\s+(\d+(?:\s*{_SUFIJO})?)[ \t]*(?:\.(?!\d)|$)")
_ART_PALABRA = re.compile(r"(?m)^[ \t]*(?:Art[íi]culo|ART[ÍI]CULO)\s+([a-záéíóúü]+(?:\s+y\s+[a-záéíóúü]+)?(?:\s+(?:bis|ter|qu[aá]ter))?)[ \t]*(?:\.(?!\d)|$)")
_DISP_LINEA = re.compile(r"(?m)^[ \t]*((?:Disposici[oó]n|DISPOSICI[ÓO]N)\s+(?:adicional|transitoria|derogatoria|final|ADICIONAL|TRANSITORIA|DEROGATORIA|FINAL)\s+[\wáéíóúüÁÉÍÓÚ]+(?:\s+(?:bis|ter))?)[ \t]*(?:\.(?!\d)|$)")
_NORMA_TITULO = re.compile(
    r"^(Constituci[oó]n Espa[ñn]ola|(?:Ley Org[áa]nica|Ley|Real Decreto(?:-ley| Legislativo)?|Decreto(?:-ley| Legislativo)?|Orden|Resoluci[oó]n|"
    r"Reglamento|Acuerdo|Instrucci[oó]n|Circular)\b[^,]{0,40}?\d+/\d{2,4}|Real Decreto de \d+ de \w+ de \d{4}|Ley de \d+ de \w+ de \d{4}|"
    r"Reglamento \(UE\)|Directiva|Tratado|Carta)", re.I)
_ENCABEZADO = re.compile(r"(?m)^[ \t]*(?:T[ÍI]TULO|CAP[ÍI]TULO|SECCI[ÓO]N|LIBRO|SUBSECCI[ÓO]N|Secci[óo]n \d|Subsecci[óo]n \d|PREÁMBULO|ANEXO)\b")
# Anotaciones del BOE que no empiezan por «Se modifica…» (remisiones, correcciones, comentarios): no son texto de la norma.
_ANOTACION = re.compile(
    r"^(?:V[ée]ase\b|T[ée]nganse en cuenta|Redactado\b|Art[íi]culo redactado|Apartado redactado|Se renumera|Se deja sin contenido|Se suprime|"
    r"\(\*\)|En el mismo sentido|El Acuerdo del Pleno|Esta (?:modificaci[óo]n|actualizaci[óo]n|redacci[óo]n)|Seg[úu]n la redacci[óo]n)", re.I)
_MOJIBAKE = re.compile(r"Ã[©¡³±º­]|â€|\ufffd|Â ")
_FORMATO_MANUAL = re.compile(r"T[íi]tulo provisional|Divisi[oó]n autom[áa]tica|^\s*[•▪●]\s", re.M)
_RANGO = {"Ley Orgánica": "Ley Orgánica", "Real Decreto Legislativo": "Real Decreto Legislativo", "Real Decreto-ley": "Real Decreto-ley"}


# ---------------------------------------------------------------- utilidades de texto
def _sin_acentos(s):
    return "".join(c for c in unicodedata.normalize("NFD", s or "") if unicodedata.category(c) != "Mn")


def palabras(texto):
    """Palabras normalizadas (minúsculas, sin acentos ni signos): lo único que se compara con el BOE."""
    return re.findall(r"[a-z0-9ñ]+", _sin_acentos((texto or "").replace("\u00ad", "")).lower())  # el guion blando (invisible) parte palabras


def _shingles(pal, n=4):
    return {tuple(pal[i:i + n]) for i in range(max(len(pal) - n + 1, 1))}


def similitud(a, b):
    """(contenido_de_a_en_b, contenido_de_b_en_a) con n-gramas de 4 palabras; (1, 1) si ambos son iguales."""
    pa, pb = palabras(a), palabras(b)
    if pa == pb:
        return 1.0, 1.0
    if not pa or not pb:
        return 0.0, 0.0
    sa, sb = _shingles(pa), _shingles(pb)
    inter = len(sa & sb)
    return inter / len(sa), inter / len(sb)


def _tokens_con_posicion(texto):
    return [(m.group(0).replace("\u00ad", ""), m.start()) for m in re.finditer(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9\u00ad]+", texto or "")]


def fragmento_distinto(a, b, ancho=170):
    """Primer trozo del texto `a` cuyos grupos de 4 palabras no aparecen en `b` (para ver QUÉ difiere). '' si no hay."""
    toks = _tokens_con_posicion(a)
    norm = [_sin_acentos(t).lower() for t, _ in toks]
    sb = _shingles(palabras(b))
    for i in range(max(len(norm) - 3, 1)):
        if tuple(norm[i:i + 4]) not in sb:
            ini = toks[i][1]
            return re.sub(r"\s+", " ", a[max(ini - 20, 0):ini + ancho]).strip()
    return ""


def etiqueta_articulo(txt):
    """'17 bis' -> '17 bis'; 'primero' -> '1' (palabras de normas antiguas); None si no se puede interpretar."""
    txt = re.sub(r"\s+", " ", (txt or "").strip().lower())
    m = re.match(rf"^(\d+)(?:\s+({_SUFIJO}))?$", txt)
    if m:
        return f"{int(m.group(1))} {m.group(2).replace('quater', 'quáter')}".strip() if m.group(2) else str(int(m.group(1)))
    suf = ""
    partes = txt.split(" ")
    if len(partes) > 1 and re.fullmatch(_SUFIJO, partes[-1]):
        suf, txt = " " + partes[-1].replace("quater", "quáter"), " ".join(partes[:-1])
    n = boe_texto.numero_articulo(f"Artículo {txt}")
    return f"{n}{suf}" if n is not None else None


def etiqueta_disposicion(txt):
    return re.sub(r"\s+", " ", _sin_acentos(txt).lower().strip())


# ---------------------------------------------------------------- carga de lo guardado
def cargar_desde_export(raiz, oposiciones=None):
    """Lee la rama `temario-export` (<OPO>/<bloque>/<tema>.md). Devuelve [{op, bloque, tema, titulo, fichas:[{id,titulo,texto}]}]."""
    import glob
    temas = []
    for f in sorted(glob.glob(os.path.join(raiz, "*", "*", "*.md"))):
        op, bloque, tema = os.path.relpath(f, raiz)[:-3].split(os.sep)
        if op in EXCLUIDAS or (oposiciones and op not in oposiciones):
            continue
        s = open(f, encoding="utf-8").read()
        titulo = s.split("\n", 1)[0].lstrip("# ").strip()
        partes = re.split(r"(?m)^## Ficha `([^`]+)` — (.*)$", s)
        fichas = []
        for i in range(1, len(partes), 3):
            cuerpo = re.sub(r"^\s*<!--.*?-->\s*", "", partes[i + 2], count=1, flags=re.S)
            fichas.append({"id": partes[i], "titulo": partes[i + 1].strip(), "texto": cuerpo.strip()})
        temas.append({"op": op, "bloque": bloque, "tema": tema, "titulo": titulo, "fichas": fichas})
    return temas


def cargar_desde_firestore(db, oposiciones=None):
    from oposiciones import OPOSICIONES
    temas = []
    for op, datos in OPOSICIONES.items():
        if op in EXCLUIDAS or (oposiciones and op not in oposiciones):
            continue
        for bloque in list(db.collection(datos["coleccion_temario"]).stream()):
            for tema in list(bloque.reference.collection("temas").stream()):
                fichas = [{"id": s.id, "titulo": (s.to_dict() or {}).get("titulo", ""), "texto": (s.to_dict() or {}).get("texto", "")}
                          for s in tema.reference.collection("subbloques").stream()]
                fichas.sort(key=lambda x: x["id"])
                temas.append({"op": op, "bloque": bloque.id, "tema": tema.id, "titulo": (tema.to_dict() or {}).get("titulo", ""), "fichas": fichas})
    return temas


# ---------------------------------------------------------------- normas
# Normas que se guardan con un título sin «número/año» y que el BOE identifica por su id (título de la ficha -> id del BOE).
ALIAS_NORMAS = (
    (re.compile(r"^Resoluci[oó]n de 24 de febrero de 1982", re.I), "BOE-A-1982-5196"),   # Reglamento del Congreso de los Diputados
    (re.compile(r"^Texto refundido del Reglamento del Senado", re.I), "BOE-A-1994-10830"),
    (re.compile(r"^Resoluci[oó]n de 13 de mayo de 2019", re.I), "BOE-A-2019-7414"),       # IV Convenio único del personal laboral de la AGE
    (re.compile(r"^Decreto de 14 de noviembre de 1958", re.I), "BOE-A-1958-18486"),        # Reglamento del Registro Civil (vigente en parte)
)


def _alias(titulo):
    for rx, boe_id in ALIAS_NORMAS:
        if rx.match((titulo or "").strip()):
            return boe_id
    return None


def es_titulo_de_norma(titulo):
    return bool(_NORMA_TITULO.match((titulo or "").strip())) or _alias(titulo) is not None


def agrupar_normas(tema):
    """{titulo_norma: [fichas]} (en orden) para las fichas cuyo título es una norma; el resto (contenido propio) va aparte."""
    normas, propias = {}, []
    for f in tema["fichas"]:
        if es_titulo_de_norma(f["titulo"]):
            normas.setdefault(re.sub(r"\s+", " ", f["titulo"]).strip(" ."), []).append(f)
        else:
            propias.append(f)
    return normas, propias


def _norm_titulo(t):
    return re.sub(r"[^a-z0-9]+", " ", _sin_acentos(t).lower()).strip()


_DESIGNACION = re.compile(
    r"^((?:Ley Org[áa]nica|Ley|Real Decreto(?:-ley| Legislativo)?|Decreto(?:-ley| Legislativo)?|Orden|Resoluci[oó]n|Instrucci[oó]n|Circular)\s+"
    r"(?:[A-ZÁÉÍÓÚ]+/)*\d+/\d{2,4}|(?:Real Decreto|Ley|Decreto) de \d+ de \w+ de \d{4})", re.I)


def resolver_boe_id(titulo, buscar=None):
    """Id BOE de una norma por su título (búsqueda en la API de datos abiertos por su designación: «Ley 39/2015», «Orden HAP/1949/2014»,
    «Real Decreto de 14 de septiembre de 1882»). None si no hay coincidencia clara o si no es del BOE (UE, CGPJ…)."""
    if re.match(r"^Constituci[oó]n Espa[ñn]ola", titulo, re.I):
        return "BOE-A-1978-31229"
    if _alias(titulo):
        return _alias(titulo)
    if re.match(r"^(Reglamento \((?:UE|CE)\)|Directiva|Tratado|Carta)", titulo, re.I):
        return None  # EUR-Lex/DOUE u otra fuente: no comprobable contra el BOE consolidado
    m = _DESIGNACION.match(titulo.strip())
    if not m:
        return None
    designacion = m.group(1)
    buscar = buscar or _buscar_api
    objetivo = _norm_titulo(titulo)
    prefijo = _norm_titulo(designacion)
    mejores = []
    for cand in buscar(designacion):
        t = _norm_titulo(cand.get("titulo", ""))
        if not t.startswith(prefijo):
            continue
        comun = 0
        for x, y in zip(t, objetivo):
            if x != y:
                break
            comun += 1
        if comun >= min(len(t), len(objetivo), 60):
            mejores.append((comun, cand["identificador"]))
    return max(mejores)[1] if mejores else None


def _buscar_api(designacion):
    q = json.dumps({"query": {"query_string": {"query": f'titulo:"{designacion}"'}}})
    for intento in range(3):
        try:
            return base._get(f"{base.BASE_BOE}/legislacion-consolidada", params={"query": q, "limit": 20}).json().get("data") or []
        except Exception:  # noqa: BLE001 -- red/API: se informa como «no resuelta», no rompe la auditoría
            time.sleep(2 * (intento + 1))
    return []


def _parrafos_vigentes(nodo):
    """Párrafos del texto vigente: se saltan los <blockquote> (redacciones anteriores, «Téngase en cuenta», notas de reforma) y las
    notas de pie, que son historia legislativa y no están en lo guardado."""
    for hijo in nodo:
        if hijo.tag == "blockquote":
            continue
        if hijo.tag == "p":
            if not (hijo.get("class") or "").startswith("nota_pie"):
                yield "".join(hijo.itertext()).strip()
        else:
            yield from _parrafos_vigentes(hijo)


_PENDIENTE = re.compile(r"T[eé]ngase en cuenta.{0,400}?(?:entra(?:r[aá])? en vigor|tendr[aá] efectos|producir[aá] efectos)", re.S | re.I)


def _pendiente(version):
    """Versión SIN fecha de vigencia cuya nota dice que entra en vigor más adelante o con un hecho futuro (p. ej. la reforma del Reglamento del Congreso de
    julio de 2026, que «entra en vigor en la XVI legislatura»): todavía no es el texto aplicable."""
    if version.get("fecha_vigencia"):
        return False
    return bool(_PENDIENTE.search(" ".join("".join(version.itertext()).split())))


def _version_vigente(versiones, hoy):
    """De las versiones de un bloque (el BOE NO las da ordenadas), la última PUBLICADA que ya esté en vigor. Contrastado el 20-12-2026 con el texto
    consolidado de la web del BOE en 121 bloques donde las reglas «mayor fecha de vigencia» y «última de la lista» discrepaban: acierta «última publicada»
    en 120 (la de mayor vigencia fallaba en 50: p. ej. una versión con vigencia 1-6-2024 que una norma posterior dejó sin efecto)."""
    ya = [v for v in versiones if (v.get("fecha_vigencia") or "00000000") <= hoy and not _pendiente(v)]
    return max(ya or versiones, key=lambda v: (v.get("fecha_publicacion") or "", v.get("fecha_vigencia") or ""))


def preceptos_boe(xml_texto, hoy=None):
    """{etiqueta: {'titulo','texto','derogado'}} del XML de /texto: artículos y disposiciones, última versión de cada bloque."""
    raiz = ET.fromstring(xml_texto)
    hoy = hoy or datetime.date.today().strftime("%Y%m%d")
    salida = {}
    for b in raiz.iter("bloque"):
        titulo = (b.get("titulo") or "").strip()
        if b.get("tipo") not in ("precepto", None) and not re.match(r"^(Art|Disposici)", titulo, re.I):
            continue
        m = re.match(r"^Art(?:[íi]culos?|s?\.?)\s+(.*)$", titulo, re.I)  # «Artículo 5», «Art 5» (normas antiguas), «Art. 5»
        if m:
            clave = etiqueta_articulo(re.sub(r"\.$", "", m.group(1)))
            clave = f"art:{clave}" if clave else None
        elif re.match(r"^Disposici", titulo, re.I):
            clave = "disp:" + etiqueta_disposicion(titulo)
        else:
            continue
        versiones = b.findall("version")
        if not clave or not versiones:
            continue
        v = _version_vigente(versiones, hoy)
        # las notas «nota_pie» son historia legislativa del BOE, no texto de la norma (en lo guardado ya se quitan)
        texto = "\n".join(_parrafos_vigentes(v)).replace("\u00ad", "")  # guiones blandos del BOE: invisibles pero parten las palabras
        texto = boe_texto.quitar_notas_consolidadas(texto, conservar_efecto_pendiente=True)
        salida[clave] = {"titulo": titulo, "texto": texto, "derogado": boe_texto.esta_derogado(texto) or len(palabras(texto)) < 3}
    return salida


def _clave_orden(k):
    m = re.match(r"^(art|disp):(\d+)?\s*(.*)$", k)
    return (0 if k.startswith("art:") else 1, int(m.group(2) or 0) if m else 0, k)


def comprimir(claves):
    """['art:1','art:2','art:3','art:7'] -> '1-3, 7' (solo legible; los bis/ter/disposiciones van sueltos)."""
    nums, otros = [], []
    for k in sorted(claves, key=_clave_orden):
        if re.fullmatch(r"art:\d+", k):
            nums.append(int(k[4:]))
        else:
            otros.append(k.replace("art:", "").replace("disp:", "disp. "))
    partes, i = [], 0
    while i < len(nums):
        j = i
        while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
            j += 1
        partes.append(str(nums[i]) if i == j else f"{nums[i]}-{nums[j]}")
        i = j + 1
    return ", ".join(partes + otros)


_NOTA_EN_LINEA = re.compile(
    r"(?:Se\s+(?:modific|sustituy|a[ñn]ad|suprim|deroga|renumer|incluy|introduc|dej)\w*|T[ée]nganse?\s+en\s+cuenta|V[ée]ase|Redactad[oa]|"
    r"Art[íi]culo\s+redactado|Apartado\s+redactado)[^\n]{0,600}?Ref\.\s*BOE-A-[\w-]+(?:#[\w-]+)?\.?", re.I)


def texto_para_comparar(fichas):
    """Texto de las fichas de una norma sin lo que NO es articulado: notas del BOE (en línea o en línea propia), anotaciones,
    cabeceras de PDF y encabezados de capítulo."""
    partes = []
    for f in fichas:
        t = boe_texto.quitar_cabeceras_pdf(boe_texto.quitar_notas_consolidadas(f["texto"], conservar_efecto_pendiente=True))
        t = _NOTA_EN_LINEA.sub(" ", t)
        partes.append("\n".join(ln for ln in t.split("\n") if not _ANOTACION.match(ln.strip())))
    return "\n".join(partes)


def _sin_anotaciones(texto):
    """Quita de un texto las anotaciones/notas (líneas «(*)…», «Téngase en cuenta…», etc.) igual que se hace con lo guardado, para comparar lo mismo con lo mismo."""
    t = _NOTA_EN_LINEA.sub(" ", texto or "")
    return "\n".join(ln for ln in t.split("\n") if not _ANOTACION.match(ln.strip()))


def _shingles_por_parrafo(texto):
    """Grupos de 4 palabras DENTRO de cada párrafo (los que cruzan de un párrafo a otro no cuentan: lo guardado puede llevar entre medias textos citados)."""
    salida = set()
    for ln in (texto or "").split("\n"):
        pal = palabras(ln)
        if len(pal) >= 4:
            salida |= _shingles(pal)
    return salida or _shingles(palabras(texto))


def preceptos_guardados(fichas):
    """{etiqueta: texto} de lo guardado partiendo por las cabeceras «Artículo N.» (solo para saber QUÉ preceptos hay, no para comparar)."""
    texto = texto_para_comparar(fichas)
    cortes = []
    for rx, pref in ((_ART_LINEA, "art:"), (_ART_PALABRA, "art:")):
        for m in rx.finditer(texto):
            et = etiqueta_articulo(m.group(1))
            if et:
                cortes.append((m.start(), pref + et))
    for m in _DISP_LINEA.finditer(texto):
        cortes.append((m.start(), "disp:" + etiqueta_disposicion(m.group(1))))
    cortes.sort()
    salida = defaultdict(str)
    for i, (ini_, clave) in enumerate(cortes):
        fin_ = cortes[i + 1][0] if i + 1 < len(cortes) else len(texto)
        salida[clave] += texto[ini_:fin_] + "\n"
    # una «cabecera» sin cuerpo (p. ej. «Disposición adicional primera.» dentro de una lista de citas) no es un precepto guardado
    return {k: v for k, v in salida.items() if len(palabras(v)) >= 5}


UMBRAL_AUSENTE = 0.5  # contención por debajo de la cual se considera que el precepto NO está en lo guardado (lo común entre preceptos da ~0,2-0,4)


def comparar_norma(texto_guardado, boe, etiquetas_guardadas=None):
    """Compara el texto guardado de una norma (str) con el vigente del BOE ({etiqueta: {...}}), precepto a precepto, por CONTENCIÓN:
    qué parte del precepto del BOE aparece en lo guardado (da igual cómo estén partidas o numeradas las fichas).
    - presentes: contención >= UMBRAL_DESFASE; alterados: su etiqueta está guardada pero el texto no coincide con el vigente;
      ausentes: ni su etiqueta ni su texto están (la contención baja de artículos parecidos no cuenta como presencia).
    - extra: fracción de lo guardado que no está en NINGÚN precepto vigente del BOE (texto sobrante, derogado o ajeno)."""
    S = _shingles(palabras(texto_guardado))
    todo_boe = set()
    presentes, ausentes, alterados = [], [], []
    for k in sorted(boe, key=_clave_orden):
        v = boe[k]
        texto_boe = _sin_anotaciones(v["texto"])
        pal = palabras(texto_boe)
        if v["derogado"] or len(pal) < 4:
            continue
        B = _shingles_por_parrafo(texto_boe)
        todo_boe |= B
        c = len(B & S) / len(B)
        if etiquetas_guardadas is None:
            esta = c >= UMBRAL_AUSENTE  # sin etiquetas, solo se puede juzgar por el texto
        else:
            esta = k in etiquetas_guardadas
        if c >= UMBRAL_DESFASE:
            presentes.append(k)
        elif not esta:
            ausentes.append(k)
        else:
            alterados.append({"precepto": k, "contencion": round(c, 3), "falta_en_guardado": fragmento_distinto(v["texto"], texto_guardado)})
    sobrante = len(S - todo_boe) / max(len(S), 1)
    return {
        "boe_vigentes": len(presentes) + len(ausentes) + len(alterados), "presentes": len(presentes),
        "ausentes": comprimir(ausentes), "n_ausentes": len(ausentes),
        "alterados": alterados, "extra_pct": round(100 * sobrante, 1),
        "extra_ejemplo": fragmento_distinto(texto_guardado, " ".join(v["texto"] for v in boe.values())) if sobrante > 0.03 else "",
    }


# ---------------------------------------------------------------- higiene de fichas
def _hash(t):
    return hashlib.sha256(re.sub(r"\s+", " ", t.strip().lower()).encode()).hexdigest()[:14]


def higiene_ficha(f, revisar_notas=True):
    """Lista de avisos (str) de una ficha."""
    t = f["texto"] or ""
    av = []
    if not t.strip():
        return ["vacía"]
    if len(t.strip()) < MIN_FICHA:
        av.append(f"muy corta ({len(t.strip())} caracteres)")
    if _MOJIBAKE.search(t):
        av.append("caracteres rotos de codificación")
    if _FORMATO_MANUAL.search(t):
        av.append("restos de formato manual («Título provisional»/«División automática»/viñetas)")
    if revisar_notas and any(boe_texto.es_nota_consolidada(ln, conservar_efecto_pendiente=True) for ln in t.split("\n")):
        av.append("queda alguna nota de historia legislativa del BOE")
    ultima = t.strip().split("\n")[-1].strip()
    if len(t.strip()) >= MIN_FICHA and ultima and ultima[-1].isalpha() and ultima[-1].islower() and len(ultima) > 40:
        av.append("podría estar truncada (acaba sin punto a mitad de frase)")
    return av


# ---------------------------------------------------------------- auditoría
def auditar(temas, descargar_xml=None, buscar=None, on_norma=None, revisar_notas=True):
    """Devuelve {'temas': [...], 'duplicados': [...], 'resumen': {...}}."""
    descargar_xml = descargar_xml or _descargar_xml
    ids, xmls = {}, {}
    informe_temas, hashes = [], defaultdict(list)
    for t in temas:
        normas, propias = agrupar_normas(t)
        entrada = {"op": t["op"], "bloque": t["bloque"], "tema": t["tema"], "titulo": t["titulo"], "fichas": len(t["fichas"]),
                   "caracteres": sum(len(f["texto"]) for f in t["fichas"]), "normas": [], "propias": len(propias),
                   "titulos_propias": sorted({f["titulo"][:70] for f in propias})[:8], "higiene": []}
        for f in t["fichas"]:
            hashes[(t["op"], _hash(f["texto"]))].append(f"{t['bloque']}/{t['tema']}/{f['id']}")
            for a in higiene_ficha(f, revisar_notas):
                entrada["higiene"].append({"ficha": f["id"], "aviso": a})
        for titulo, fichas in normas.items():
            r = {"norma": titulo[:150], "fichas": len(fichas)}
            if titulo not in ids:
                ids[titulo] = resolver_boe_id(titulo, buscar)
            boe_id = ids[titulo]
            r["boe_id"] = boe_id
            if boe_id:
                if boe_id not in xmls:
                    try:
                        xmls[boe_id] = preceptos_boe(descargar_xml(boe_id))
                    except Exception as e:  # noqa: BLE001
                        xmls[boe_id] = None
                        r["error"] = f"no se pudo descargar del BOE: {e}"
                if xmls[boe_id] is not None:
                    r.update(comparar_norma(texto_para_comparar(fichas), xmls[boe_id], set(preceptos_guardados(fichas))))
                elif "error" not in r:
                    r["error"] = "no se pudo descargar del BOE"
            else:
                r["nota"] = "norma no comprobable contra el BOE consolidado (UE u otra fuente) o no resuelta"
                r["guardados"] = len(preceptos_guardados(fichas))
            entrada["normas"].append(r)
            if on_norma:
                on_norma(t, r)
        informe_temas.append(entrada)
    duplicados = [{"op": op, "ubicaciones": ubic} for (op, _h), ubic in hashes.items() if len(ubic) > 1]
    resumen = {"temas": len(informe_temas), "fichas": sum(e["fichas"] for e in informe_temas), "normas_resueltas": len({i for i in ids.values() if i}),
               "normas_sin_boe": sum(1 for v in ids.values() if not v), "duplicados": len(duplicados)}
    return {"temas": informe_temas, "duplicados": duplicados, "resumen": resumen}


def _descargar_xml(boe_id):
    """XML consolidado completo de una norma. Reintenta (el BOE da 503 a ratos) y guarda caché en disco si AUDITORIA_CACHE existe."""
    carpeta = os.environ.get("AUDITORIA_CACHE")
    ruta = os.path.join(carpeta, f"{boe_id}.xml") if carpeta else None
    if ruta and os.path.exists(ruta):
        return open(ruta, "rb").read()
    ultimo = None
    for intento in range(5):
        try:
            contenido = base._get(f"{base.BASE_BOE}/legislacion-consolidada/id/{boe_id}/texto", accept="application/xml").content
            if ruta:
                os.makedirs(carpeta, exist_ok=True)
                open(ruta, "wb").write(contenido)
            return contenido
        except Exception as e:  # noqa: BLE001
            ultimo = e
            time.sleep(3 * (intento + 1))
    raise ultimo


# ---------------------------------------------------------------- informe legible
def informe_markdown(res):
    L = ["# Auditoría de cobertura del temario (solo lectura)", "", f"Resumen: {json.dumps(res['resumen'], ensure_ascii=False)}", ""]
    por_op = defaultdict(list)
    for t in res["temas"]:
        por_op[t["op"]].append(t)
    for op, temas in por_op.items():
        L += [f"## {op}", ""]
        for t in temas:
            L.append(f"### {t['bloque']}/{t['tema']} — {t['titulo'][:160]}  ({t['fichas']} fichas, {t['caracteres']:,} car.)".replace(",", "."))
            for n in t["normas"]:
                if n.get("boe_id") and "boe_vigentes" in n:
                    estado = "OK" if not (n["alterados"] or n["extra_pct"] > 3) else "REVISAR"
                    L.append(f"- [{estado}] {n['norma'][:110]} ({n['boe_id']}): BOE {n['boe_vigentes']} vigentes · presentes {n['presentes']}"
                             + (f" · AUSENTES {n['n_ausentes']}: {n['ausentes'][:200]}" if n["n_ausentes"] else "")
                             + (f" · ALTERADOS {len(n['alterados'])}: " + ", ".join(d['precepto'].replace('art:', '') for d in n['alterados'][:12]) if n["alterados"] else "")
                             + (f" · EXTRA {n['extra_pct']} %: «{n['extra_ejemplo'][:140]}»" if n["extra_pct"] > 3 else ""))
                else:
                    L.append(f"- [SIN BOE] {n['norma'][:110]}: {n.get('error') or n.get('nota')} ({n.get('guardados', '?')} preceptos guardados)")
            if t["propias"]:
                L.append(f"- contenido propio/otro: {t['propias']} fichas ({'; '.join(t['titulos_propias'][:4])})")
            for h in t["higiene"][:6]:
                L.append(f"- higiene `{h['ficha']}`: {h['aviso']}")
            L.append("")
    L += ["## Textos duplicados dentro de la misma oposición", ""]
    L += [f"- {d['op']}: " + " = ".join(d["ubicaciones"][:4]) for d in res["duplicados"][:300]]
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--export", help="Directorio con la copia de la rama temario-export")
    ap.add_argument("--firestore", action="store_true")
    ap.add_argument("--oposiciones", default="")
    ap.add_argument("--salida", default="auditoria_cobertura_temario")
    args = ap.parse_args()
    ops = {o.strip() for o in args.oposiciones.split(",") if o.strip()} or None
    if args.export:
        temas = cargar_desde_export(args.export, ops)
    elif args.firestore:
        db = base._db()
        if db is None:
            sys.exit("Sin credenciales de Firebase.")
        temas = cargar_desde_firestore(db, ops)
    else:
        sys.exit("Indica --export DIR o --firestore.")
    res = auditar(temas, revisar_notas=not args.export)  # la copia exportada es anterior a la limpieza de notas
    with open(args.salida + ".json", "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    with open(args.salida + ".md", "w", encoding="utf-8") as f:
        f.write(informe_markdown(res))
    print(json.dumps(res["resumen"], ensure_ascii=False))
    if os.environ.get("AUDITORIA_IMPRIMIR"):  # en Actions el artefacto no se puede bajar desde el sandbox: se deja todo en el registro
        print("=====INFORME=====")
        print(informe_markdown(res))
        print("=====JSON=====")
        print(json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    main()
