"""Rellena dos huecos del tema III.1 de GACE tras el programa oficial 2026
(«Políticas de modernización de la AGE. La Agenda Digital para España. La
calidad de los servicios públicos y de atención al ciudadano. Mejora
Regulatoria y Análisis de Impacto Normativo»):

1) AGENDA DIGITAL: copia a `Temario GACE/bloque_03/tema_01` las fichas de
   España Digital 2026 (ejes, planes, Plan de Digitalización de las AAPP) que
   ya están en `Temario AGE/bloque_01/tema_06` (ids sub_ad_NNN).
2) ANÁLISIS DE IMPACTO NORMATIVO: texto consolidado literal del Real Decreto
   931/2017 (Memoria del AIN), descargado de la API de datos abiertos del BOE
   (ids sub_ain_NNN).

ADITIVO e IDEMPOTENTE: escribe solo fichas con esos ids (repetirlo las
sobrescribe con lo mismo), nunca borra ni toca otras fichas.

USO:
  python cargar_temario_gace_iii1.py --preview [--boe-id BOE-A-XXXX-NNNNN]
  python cargar_temario_gace_iii1.py --subir   [--boe-id ...]
FIREBASE_CREDENTIALS_JSON (o FIREBASE_KEY_PATH) para leer/escribir.
"""
import argparse
import json
import os
import re
import sys
from datetime import datetime

import requests

COL_GACE = "Temario GACE"
COL_AGE = "Temario AGE"
DESTINO = ("bloque_03", "tema_01")
ORIGEN_AGENDA = ("bloque_01", "tema_06")
# id de ficha de origen -> título esperado (guarda: si no coincide, no se copia nada)
FICHAS_AGENDA = {
    "sub_div_04": "Agenda Digital España 2026",
    "sub_div_05": "Ejes estratégicos",
    "sub_div_06": "Ejes transversales",
    "sub_div_07": "Consejo consultivo y de seguimiento",
    "sub_div_08": "Plan para la Conectividad y las Infraestructuras Digitales",
    "sub_div_09": "Estrategia de Impulso de la Tecnología 5G",
    "sub_div_10": "Otros planes",
}
RD_NUMERO = "931/2017"
RD_PALABRAS = "impacto normativo"
BASE_BOE = "https://www.boe.es/datosabiertos/api"
SALIDA = "preview_cargar_temario_gace_iii1.json"


def _db():
    import firebase_admin
    from firebase_admin import credentials, firestore

    if not firebase_admin._apps:
        cred_json = os.getenv("FIREBASE_CREDENTIALS_JSON")
        if cred_json:
            cred = credentials.Certificate(json.loads(cred_json))
        else:
            ruta = os.getenv("FIREBASE_KEY_PATH", "clave-firebase.json")
            if not os.path.exists(ruta):
                return None
            cred = credentials.Certificate(ruta)
        firebase_admin.initialize_app(cred)
    return firestore.client()


def _subbloques_ref(db, coleccion, bloque, tema):
    return db.collection(coleccion).document(bloque).collection("temas").document(tema).collection("subbloques")


# ---------------------------------------------------------------- Agenda Digital

def fichas_agenda(db):
    """Fichas de España Digital 2026 a copiar, con id y título nuevos. Lanza
    ValueError si las fichas de origen no son las esperadas."""
    ref = _subbloques_ref(db, COL_AGE, *ORIGEN_AGENDA)
    salida = []
    for n, (sub_id, titulo_esperado) in enumerate(FICHAS_AGENDA.items(), 1):
        snap = ref.document(sub_id).get()
        d = snap.to_dict() if snap.exists else None
        if not d or (d.get("titulo") or "").strip() != titulo_esperado or len((d.get("texto") or "").split()) < 20:
            raise ValueError(f"La ficha de origen {sub_id} no es la esperada ({titulo_esperado!r}).")
        titulo = d["titulo"].strip()
        if not titulo.lower().startswith("agenda"):
            titulo = f"Agenda España Digital 2026: {titulo}"
        salida.append({
            "id": f"sub_ad_{n:03d}", "titulo": titulo[:120], "texto": d["texto"],
            "fuente": f"Copia de Temario AGE/{ORIGEN_AGENDA[0]}/{ORIGEN_AGENDA[1]}/{sub_id}",
        })
    return salida


# ---------------------------------------------------------------- RD 931/2017

def _get(url, params=None, accept="application/json"):
    resp = requests.get(url, params=params, headers={"Accept": accept}, timeout=60)
    resp.raise_for_status()
    return resp


def _recoger_normas(dato, acumulado):
    if isinstance(dato, dict):
        if "identificador" in dato and "titulo" in dato:
            acumulado.append(dato)
        for v in dato.values():
            _recoger_normas(v, acumulado)
    elif isinstance(dato, list):
        for v in dato:
            _recoger_normas(v, acumulado)
    return acumulado


def resolver_id_boe(numero=RD_NUMERO, palabras=RD_PALABRAS):
    """Busca en la API del BOE el identificador de la norma `numero` cuyo
    título contenga `palabras`. Devuelve (id, titulo) o lanza ValueError."""
    consultas = [
        json.dumps({"query": {"query_string": {"query": f'titulo:"{palabras}" AND titulo:"{numero}"'}}}),
        json.dumps({"query": {"query_string": {"query": f"titulo:({palabras.replace(' ', ' AND ')}) AND titulo:{numero.replace('/', '-')}"}}}),
        json.dumps({"query": {"query_string": {"query": f"{numero} impacto normativo"}}}),
    ]
    for q in consultas:
        try:
            dato = _get(f"{BASE_BOE}/legislacion-consolidada", params={"query": q, "limit": 20}).json()
        except Exception as e:  # la API no está documentada byte a byte: se prueba otra consulta
            print(f"   consulta sin éxito ({type(e).__name__}): {str(e)[:120]}")
            continue
        for n in _recoger_normas(dato, []):
            titulo = str(n.get("titulo", ""))
            if numero in titulo and palabras.lower() in titulo.lower():
                return str(n["identificador"]), titulo
    raise ValueError("No se pudo resolver el identificador del BOE; usa --boe-id.")


def _versiones_desde_xml(contenido):
    from defusedxml import ElementTree as ET

    raiz = ET.fromstring(contenido)
    versiones = []
    for v in raiz.iter("version"):
        parrafos = (" ".join("".join(h.itertext()).split()) for h in v)
        versiones.append({"fecha": v.get("fecha_publicacion") or "", "texto": "\n".join(p for p in parrafos if p)})
    return sorted(versiones, key=lambda x: x["fecha"], reverse=True)


def texto_consolidado(boe_id, acepta_bloque=None, devolver_bloques=None):
    """Texto vigente de los artículos (y anexo, si el BOE lo sirve) de la norma.
    `acepta_bloque(id_bloque)` -> bool permite quedarse solo con algunos artículos.
    `devolver_bloques`: lista a la que se añaden (id_bloque, texto) de cada bloque descargado."""
    meta = _get(f"{BASE_BOE}/legislacion-consolidada/id/{boe_id}/metadatos").json()
    titulo = None
    for n in _recoger_normas(meta, []):
        titulo = n.get("titulo")
        break
    if not titulo:
        def buscar(d):
            if isinstance(d, dict):
                if "titulo" in d and isinstance(d["titulo"], str):
                    return d["titulo"]
                for v in d.values():
                    r = buscar(v)
                    if r:
                        return r
            elif isinstance(d, list):
                for v in d:
                    r = buscar(v)
                    if r:
                        return r
        titulo = buscar(meta)
    indice = _get(f"{BASE_BOE}/legislacion-consolidada/id/{boe_id}/texto/indice").json()
    ids = []

    def recoger(d):
        if isinstance(d, dict):
            if isinstance(d.get("id"), str):
                ids.append(d["id"])
            for v in d.values():
                recoger(v)
        elif isinstance(d, list):
            for v in d:
                recoger(v)
    recoger(indice)
    partes, omitidos = [], []
    for id_bloque in dict.fromkeys(ids):
        if acepta_bloque is not None:
            if not acepta_bloque(id_bloque):
                continue
        elif not re.match(r"^(a\d|an)", id_bloque):
            continue
        try:
            xml = _get(f"{BASE_BOE}/legislacion-consolidada/id/{boe_id}/texto/bloque/{id_bloque}", accept="application/xml")
            versiones = _versiones_desde_xml(xml.content)
        except Exception as e:
            omitidos.append(f"{id_bloque} ({type(e).__name__})")
            continue
        if versiones and versiones[0]["texto"].strip():
            partes.append(versiones[0]["texto"].strip())
            if devolver_bloques is not None:
                devolver_bloques.append((id_bloque, versiones[0]["texto"].strip()))
    return titulo, "\n\n".join(partes), omitidos


def fichas_ain(boe_id):
    from cargar_temario_boe import dividir_en_subbloques

    titulo, texto, omitidos = texto_consolidado(boe_id)
    if not titulo or RD_NUMERO not in titulo or RD_PALABRAS not in titulo.lower():
        raise ValueError(f"{boe_id} no es el RD {RD_NUMERO} (título del BOE: {titulo!r}).")
    if len(texto.split()) < 800:
        raise ValueError(f"Texto demasiado corto ({len(texto.split())} palabras): la descarga parece incompleta.")
    titulo = titulo.strip()
    fichas = [
        {"id": f"sub_ain_{i:03d}", "titulo": titulo[:120], "texto": sb["texto"],
         "fuente": f"BOE legislación consolidada {boe_id}"}
        for i, sb in enumerate(dividir_en_subbloques(texto), 1)
    ]
    return fichas, omitidos


# ---------------------------------------------------------------- orquestación

def construir(db, boe_id=None):
    fichas = fichas_agenda(db)
    if boe_id is None:
        boe_id, _ = resolver_id_boe()
    fichas_rd, omitidos = fichas_ain(boe_id)
    return boe_id, fichas, fichas_rd, omitidos


def subir(db, fichas):
    ref = _subbloques_ref(db, COL_GACE, *DESTINO)
    fecha = datetime.utcnow().isoformat()
    for f in fichas:
        ref.document(f["id"]).set({"titulo": f["titulo"], "texto": f["texto"], "fuente": f["fuente"], "fecha_ingesta": fecha})


def main():
    ap = argparse.ArgumentParser(description="Completar GACE III.1 (Agenda Digital y AIN).")
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--subir", action="store_true")
    ap.add_argument("--boe-id", default=None)
    args = ap.parse_args()
    if not (args.preview or args.subir):
        print("Indica --preview o --subir.")
        sys.exit(1)
    db = _db()
    if db is None:
        sys.exit("Sin credenciales de Firebase.")
    boe_id, agenda, rd, omitidos = construir(db, args.boe_id)
    existentes = [s.id for s in _subbloques_ref(db, COL_GACE, *DESTINO).stream()]
    resumen = {
        "boe_id_rd_931_2017": boe_id, "bloques_omitidos": omitidos, "fichas_existentes_en_III1": len(existentes),
        "ya_cargadas": sorted(i for i in existentes if i.startswith(("sub_ad_", "sub_ain_"))),
        "agenda": [{"id": f["id"], "titulo": f["titulo"], "caracteres": len(f["texto"])} for f in agenda],
        "rd_931_2017": [{"id": f["id"], "titulo": f["titulo"][:80], "caracteres": len(f["texto"]),
                         "inicio": f["texto"][:120]} for f in rd],
    }
    with open(SALIDA, "w", encoding="utf-8") as fh:
        json.dump(resumen, fh, ensure_ascii=False, indent=2)
    print(json.dumps(resumen, ensure_ascii=False, indent=2))
    if args.subir:
        subir(db, agenda + rd)
        print(f"✅ {len(agenda) + len(rd)} fichas escritas en {COL_GACE}/{DESTINO[0]}/{DESTINO[1]}.")


if __name__ == "__main__":
    main()
