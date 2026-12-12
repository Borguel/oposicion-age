"""MIGRACIÓN de la numeración de temas de GACE al programa oficial 2026
(Anexo VII de BOE-A-2026-24839). Ver `mapa_temas_gace_2026.py`.

Qué hace (con --subir):
  0. Copia de seguridad de todo lo que va a tocar, en la colección
     `backup_migracion_gace_2026` (temario del bloque IV y de III.1).
  1. Temario GACE bloque IV: reorganiza las fichas según el mapa (1+2 -> 1,
     3..12 -> 2..11, 13 -> 13) y crea el nuevo IV.12 «Administración
     electrónica. Asistentes de IA» con las 46 fichas de RD 4/2010 y
     RD 203/2021 que salen de III.1 más las 4 fichas de IA (`sub_ia_*`).
     Pone el enunciado oficial en IV.1, IV.12 y III.1.
  2. Reetiqueta `tema_id` (y `fichas_origen`/`fuentes[].ficha`) en:
     preguntas de exámenes oficiales, banco de IA, estadísticas y tests de
     los usuarios, preguntas falladas y favoritas, e historial de fichas.
     Cada documento tocado guarda `tema_id_antes` y la marca `programa_2026`
     (la migración se puede repetir sin efectos dobles).

Con --preview calcula todo y escribe un informe, SIN escribir en Firestore.
Con --deshacer revierte con la copia de seguridad y las marcas.

No borra preguntas ni historial de ningún usuario. Los datos personales no
salen en el informe (solo recuentos).
"""
import argparse
import json
import os
import re
import sys
from collections import Counter
from datetime import datetime

from contenido_ia_puesto_trabajo import FICHAS_GACE_IA
from mapa_temas_gace_2026 import MAPA_BLOQUE_IV, TEMA_NUEVO_IA, es_ficha_de_admin_electronica

COL_TEMARIO = "Temario GACE"
COL_EXAMENES = "examenes_oficiales_GACE"
COL_BANCO = "banco_preguntas_ia_GACE"
COL_BACKUP = "backup_migracion_gace_2026"
OPOSICION = "GACE"
MARCA = "programa_2026"
SALIDA = "informe_migracion_gace_2026.json"

TEMA_ADMIN_ELEC = f"bloque_04-tema_{TEMA_NUEVO_IA:02d}"

TITULO_IV_1 = ("Las fuentes del derecho administrativo: concepto y clases. La jerarquía de las fuentes. La ley. "
               "Tipos de leyes. Reserva de ley. Disposiciones del Gobierno con fuerza de ley: decreto-ley y "
               "decreto legislativo.")
TITULO_IV_12 = ("La Administración electrónica. Acceso electrónico de los ciudadanos a los servicios públicos. "
                "Asistentes de inteligencia artificial en el puesto de trabajo. Uso responsable y riesgos.")
TITULO_III_1 = ("Políticas de modernización de la Administración General del Estado. La Agenda Digital para "
                "España. La calidad de los servicios públicos y de atención al ciudadano. Mejora Regulatoria y "
                "Análisis de Impacto Normativo.")

_ADMIN_ELEC = re.compile(
    r"(sedes? electr[oó]nic|firma electr[oó]nic|notificaci[oó]n(es)? electr[oó]nic|interoperabilidad|"
    r"registros? electr[oó]nic|certificados? electr[oó]nic|cl@ve|actuaci[oó]n (administrativa )?automatizada|"
    r"punto de acceso general|carpeta ciudadana|expedientes? electr[oó]nic|documentos? electr[oó]nic|"
    r"identificaci[oó]n electr[oó]nic|c[oó]digo seguro de verificaci[oó]n|203/2021|4/2010|"
    r"administraci[oó]n electr[oó]nica|medios electr[oó]nicos|apoderamientos|archivo electr[oó]nic|"
    r"sello electr[oó]nic|acceso electr[oó]nico|11/2007|telem[aá]tic|fuentes abiertas|"
    r"reutilizaci[oó]n de (sistemas|aplicaciones)|esquema nacional de (seguridad|interoperabilidad))",
    re.IGNORECASE)


# --------------------------------------------------------------------------
# Lógica pura (se prueba sin Firestore)
# --------------------------------------------------------------------------

def texto_pregunta(d):
    opciones = d.get("opciones") or {}
    if isinstance(opciones, dict):
        opciones = " ".join(str(v) for v in opciones.values())
    return f"{d.get('pregunta', '')} {opciones}"


# Normas de las fichas que se QUEDAN en III.1: si la pregunta habla de ellas, no se mueve.
_SE_QUEDA_EN_III1 = re.compile(r"(movilidad sostenible|9/2025|27/2022|951/2005|208/1996|cartas? de servicios?|"
                               r"2/2006|ley org[aá]nica de educaci[oó]n|4/2023)", re.IGNORECASE)


def termino_admin_electronica(d):
    """Primer término de Administración electrónica que aparece en la pregunta
    (None si no hay o si trata de una norma que se queda en III.1)."""
    texto = texto_pregunta(d)
    if _SE_QUEDA_EN_III1.search(texto):
        return None
    m = _ADMIN_ELEC.search(texto)
    return m.group(0) if m else None


def es_pregunta_admin_electronica(d):
    return termino_admin_electronica(d) is not None


def _tema_num(tema_id):
    return int(tema_id.split("_")[1])


def etiqueta(bloque_id, tema_id, sub_id):
    return f"{bloque_id}-{tema_id}-{sub_id}"


def plan_fichas(fichas_iv, fichas_iii1):
    """Calcula el reparto nuevo de fichas.

    fichas_iv: {"tema_01": {sub_id: datos}, ... "tema_13": {...}} (estado original)
    fichas_iii1: {sub_id: datos} de bloque_03/tema_01.
    Devuelve (nuevo_iv, quedan_iii1, mapa_etiquetas) donde nuevo_iv es
    {"tema_NN": {sub_id: datos}}, quedan_iii1 las fichas que permanecen en III.1
    y mapa_etiquetas {etiqueta_vieja: etiqueta_nueva}."""
    nuevo = {f"tema_{n:02d}": {} for n in range(1, 14)}
    mapa = {}
    for viejo_t, fichas in fichas_iv.items():
        n_viejo = _tema_num(viejo_t)
        n_nuevo = MAPA_BLOQUE_IV[n_viejo]
        destino = nuevo[f"tema_{n_nuevo:02d}"]
        for sub_id in sorted(fichas):
            nuevo_id = sub_id
            if n_viejo == 2:
                # La ley se fusiona tras las fichas de las fuentes del Derecho.
                existentes = [int(m.group(1)) for s in destino if (m := re.search(r"(\d+)$", s))]
                nuevo_id = f"sub_div_{(max(existentes) if existentes else 0) + 1:03d}"
            destino[nuevo_id] = fichas[sub_id]
            nueva = etiqueta("bloque_04", f"tema_{n_nuevo:02d}", nuevo_id)
            vieja = etiqueta("bloque_04", viejo_t, sub_id)
            if nueva != vieja:
                mapa[vieja] = nueva
    quedan = {}
    movidas = 0
    for sub_id in sorted(fichas_iii1):
        datos = fichas_iii1[sub_id]
        if es_ficha_de_admin_electronica(datos.get("titulo")):
            movidas += 1
            nuevo_id = f"sub_div_{movidas:03d}"
            nuevo[f"tema_{TEMA_NUEVO_IA:02d}"][nuevo_id] = datos
            mapa[etiqueta("bloque_03", "tema_01", sub_id)] = etiqueta("bloque_04", f"tema_{TEMA_NUEVO_IA:02d}", nuevo_id)
        else:
            quedan[sub_id] = datos
    for f in FICHAS_GACE_IA:
        nuevo[f"tema_{TEMA_NUEVO_IA:02d}"][f["id"]] = {
            "titulo": f["titulo"][:120], "texto": f["texto"], "fuente": "Contenido original de la plataforma",
        }
    return nuevo, quedan, mapa


def nuevo_tema_id(tema_id, datos, mapa_etiquetas, usar_clasificador=True):
    """Tema nuevo de una pregunta. `datos` es el documento de la pregunta."""
    if not tema_id:
        return tema_id
    if tema_id.startswith("bloque_04-"):
        n = _tema_num(tema_id.split("-", 1)[1])
        return f"bloque_04-tema_{MAPA_BLOQUE_IV[n]:02d}" if n in MAPA_BLOQUE_IV else tema_id
    if tema_id == "bloque_03-tema_01":
        origen = datos.get("fichas_origen") or []
        if origen:
            return TEMA_ADMIN_ELEC if any(o in mapa_etiquetas and mapa_etiquetas[o].startswith("bloque_04-")
                                          for o in origen) else tema_id
        if usar_clasificador and es_pregunta_admin_electronica(datos):
            return TEMA_ADMIN_ELEC
    return tema_id


def nuevas_etiquetas(lista, mapa_etiquetas):
    return sorted({mapa_etiquetas.get(e, e) for e in (lista or [])})


def traducir_rendimiento(rendimiento):
    """Suma los temas 1 y 2 del bloque IV (se fusionan) y renombra el resto."""
    nuevo = {}
    for clave, datos in (rendimiento or {}).items():
        destino = nuevo_tema_id(clave, {}, {}, usar_clasificador=False)
        acum = nuevo.setdefault(destino, {"aciertos": 0, "fallos": 0, "blancos": 0})
        for k in ("aciertos", "fallos", "blancos"):
            acum[k] += int((datos or {}).get(k, 0))
    return nuevo


def traducir_lista_temas(temas):
    return list(dict.fromkeys(nuevo_tema_id(t, {}, {}, usar_clasificador=False) for t in (temas or [])))


# --------------------------------------------------------------------------
# Cola de operaciones (permite preview exacto y escritura por lotes)
# --------------------------------------------------------------------------

class Operaciones:
    """Acumula escrituras por ruta (la última gana) para aplicarlas por
    lotes o simplemente contarlas en el preview."""

    def __init__(self, db):
        self.db = db
        self._ops = {}

    def _ref(self, ruta):
        partes = ruta.split("/")
        ref = self.db.collection(partes[0])
        for i in range(1, len(partes), 2):
            ref = ref.document(partes[i])
            if i + 1 < len(partes):
                ref = ref.collection(partes[i + 1])
        return ref

    def set(self, ruta, datos):
        self._ops[ruta] = ("set", datos)

    def update(self, ruta, datos):
        previa = self._ops.get(ruta)
        if previa and previa[0] != "update":
            raise RuntimeError(f"Operaciones incompatibles sobre {ruta}")
        combinado = dict(previa[1]) if previa else {}
        combinado.update(datos)
        self._ops[ruta] = ("update", combinado)

    def delete(self, ruta):
        self._ops[ruta] = ("delete", None)

    def resumen(self):
        return dict(Counter(tipo for tipo, _ in self._ops.values()))

    def aplicar(self, tamano_lote=400):
        pendientes = list(self._ops.items())
        for i in range(0, len(pendientes), tamano_lote):
            lote = self.db.batch()
            for ruta, (tipo, datos) in pendientes[i:i + tamano_lote]:
                ref = self._ref(ruta)
                if tipo == "set":
                    lote.set(ref, datos)
                elif tipo == "update":
                    lote.update(ref, datos)
                else:
                    lote.delete(ref)
            lote.commit()
        return len(pendientes)


# --------------------------------------------------------------------------
# Lectura / copia de seguridad del temario
# --------------------------------------------------------------------------

def _clave_backup(ruta):
    return ruta.replace("/", "__")


def _leer_temario_vivo(db):
    base = db.collection(COL_TEMARIO)
    iv, temas_iv = {}, {}
    refs = base.document("bloque_04").collection("temas")
    for t in refs.stream():
        temas_iv[t.id] = t.to_dict() or {}
        iv[t.id] = {s.id: (s.to_dict() or {}) for s in refs.document(t.id).collection("subbloques").stream()}
    refs3 = base.document("bloque_03").collection("temas")
    iii1 = {s.id: (s.to_dict() or {}) for s in refs3.document("tema_01").collection("subbloques").stream()}
    tema_iii1 = (refs3.document("tema_01").get().to_dict()) or {}
    return iv, temas_iv, iii1, tema_iii1


def hacer_backup(db):
    """Guarda el estado original del temario afectado. Idempotente: si ya
    existe la marca de copia completa, no la rehace (así un reintento nunca
    guarda como «original» un estado ya migrado)."""
    meta = db.collection(COL_BACKUP).document("_meta").get()
    if meta.exists and (meta.to_dict() or {}).get("completo"):
        return False
    iv, temas_iv, iii1, tema_iii1 = _leer_temario_vivo(db)
    ops = Operaciones(db)
    for t, datos in temas_iv.items():
        ops.set(f"{COL_BACKUP}/{_clave_backup(f'bloque_04/{t}')}", {"ruta": f"bloque_04/{t}", "datos": datos})
        for s, d in iv[t].items():
            ops.set(f"{COL_BACKUP}/{_clave_backup(f'bloque_04/{t}/{s}')}", {"ruta": f"bloque_04/{t}/{s}", "datos": d})
    ops.set(f"{COL_BACKUP}/{_clave_backup('bloque_03/tema_01')}", {"ruta": "bloque_03/tema_01", "datos": tema_iii1})
    for s, d in iii1.items():
        ops.set(f"{COL_BACKUP}/{_clave_backup(f'bloque_03/tema_01/{s}')}",
                {"ruta": f"bloque_03/tema_01/{s}", "datos": d})
    ops.aplicar()
    db.collection(COL_BACKUP).document("_meta").set({"completo": True, "fecha": datetime.utcnow().isoformat(),
                                                    "documentos": len(ops._ops)})
    return True


def leer_estado_original(db):
    """Estado original del temario: la copia de seguridad si existe (fuente
    de verdad tras empezar), si no, Firestore tal cual."""
    meta = db.collection(COL_BACKUP).document("_meta").get()
    if not (meta.exists and (meta.to_dict() or {}).get("completo")):
        return _leer_temario_vivo(db)
    iv, temas_iv, iii1, tema_iii1 = {}, {}, {}, {}
    for d in db.collection(COL_BACKUP).stream():
        if d.id == "_meta":
            continue
        x = d.to_dict() or {}
        partes = x["ruta"].split("/")
        if partes[0] == "bloque_04":
            if len(partes) == 2:
                temas_iv[partes[1]] = x["datos"]
                iv.setdefault(partes[1], {})
            else:
                iv.setdefault(partes[1], {})[partes[2]] = x["datos"]
        elif len(partes) == 2:
            tema_iii1 = x["datos"]
        else:
            iii1[partes[2]] = x["datos"]
    return iv, temas_iv, iii1, tema_iii1


# --------------------------------------------------------------------------
# Fases
# --------------------------------------------------------------------------

def fase_temario(db, ops, original):
    iv, temas_iv, iii1, tema_iii1 = original
    nuevo, quedan, mapa = plan_fichas(iv, iii1)
    base = f"{COL_TEMARIO}/bloque_04/temas"
    for n in range(1, 14):
        t = f"tema_{n:02d}"
        # Documento del tema: el del tema viejo que pasa a ser éste (el nuevo IV.12 se crea
        # copiando la estructura de campos de un tema existente).
        viejo_n = {1: 1, 13: 13, TEMA_NUEVO_IA: 13}.get(n, n + 1)
        datos_tema = dict(temas_iv.get(f"tema_{viejo_n:02d}") or {})
        if n == 1:
            datos_tema["titulo"] = TITULO_IV_1
        elif n == TEMA_NUEVO_IA:
            datos_tema["titulo"] = TITULO_IV_12
            datos_tema["publicado"] = True
        ops.set(f"{base}/{t}", datos_tema)
        for s in iv.get(t, {}):               # fichas viejas que ya no van aquí
            if s not in nuevo[t]:
                ops.delete(f"{base}/{t}/subbloques/{s}")
        for s, d in nuevo[t].items():
            ops.set(f"{base}/{t}/subbloques/{s}", d)
    base3 = f"{COL_TEMARIO}/bloque_03/temas/tema_01"
    for s in iii1:
        if s not in quedan:
            ops.delete(f"{base3}/subbloques/{s}")
    ops.update(base3, {"titulo": TITULO_III_1})
    ops.update(f"{COL_TEMARIO}/bloque_04", {MARCA: True})
    return mapa, {"fichas_nuevas_por_tema": {t: len(f) for t, f in nuevo.items()},
                  "fichas_que_cambian_de_etiqueta": len(mapa),
                  "fichas_que_salen_de_III1": len(iii1) - len(quedan), "fichas_que_quedan_en_III1": len(quedan)}


def _reetiquetar_documento(ops, ruta, d, mapa, resumen, usar_clasificador=True):
    """Reetiqueta un documento de pregunta. Devuelve True si lo ha tocado."""
    if d.get(MARCA):
        resumen["ya_migradas"] += 1
        return False
    tema = d.get("tema_id")
    nuevo = nuevo_tema_id(tema, d, mapa, usar_clasificador)
    cambios = {}
    if nuevo != tema:
        cambios["tema_id"] = nuevo
    cambios_origen = {}
    if "fichas_origen" in d and nuevas_etiquetas(d["fichas_origen"], mapa) != sorted(d["fichas_origen"] or []):
        cambios_origen["fichas_origen"] = nuevas_etiquetas(d["fichas_origen"], mapa)
        cambios_origen["fichas_origen_antes"] = d["fichas_origen"]
    if d.get("fuentes"):
        nuevas = []
        for f in d["fuentes"]:
            f2 = dict(f) if isinstance(f, dict) else f
            if isinstance(f2, dict) and f2.get("ficha") in mapa:
                f2["ficha"] = mapa[f2["ficha"]]
            nuevas.append(f2)
        if nuevas != d["fuentes"]:
            cambios_origen["fuentes"] = nuevas
            cambios_origen["fuentes_antes"] = d["fuentes"]
    afectada = tema and (tema.startswith("bloque_04-") or tema == "bloque_03-tema_01")
    if not (cambios or cambios_origen or afectada):
        return False
    cambios.update(cambios_origen)
    cambios["tema_id_antes"] = tema
    cambios[MARCA] = True
    ops.update(ruta, cambios)
    resumen["reetiquetadas"] += 1
    resumen["por_tema_nuevo"][nuevo] += 1
    return True


def fase_preguntas(db, ops, coleccion, mapa):
    resumen = {"reetiquetadas": 0, "ya_migradas": 0, "por_tema_nuevo": Counter(), "iii1_a_iv12": []}
    for doc in db.collection(coleccion).stream():
        d = doc.to_dict() or {}
        antes = d.get("tema_id")
        if _reetiquetar_documento(ops, f"{coleccion}/{doc.id}", d, mapa, resumen):
            if antes == "bloque_03-tema_01" and nuevo_tema_id(antes, d, mapa) == TEMA_ADMIN_ELEC:
                resumen["iii1_a_iv12"].append({
                    "id": doc.id, "criterio": "ficha" if d.get("fichas_origen") else f"texto: {termino_admin_electronica(d)}",
                    "pregunta": (d.get("pregunta") or "")[:150]})
    resumen["por_tema_nuevo"] = dict(sorted(resumen["por_tema_nuevo"].items()))
    return resumen


def fase_usuarios(db, ops, mapa):
    res = {"usuarios": 0, "stats": 0, "tests": 0, "falladas": 0, "favoritas": 0, "ya_migrados": 0}
    for u in db.collection("usuarios").stream():
        datos = u.to_dict() or {}
        stats = ((datos.get("estadisticas") or {}).get(OPOSICION)) or {}
        ref = f"usuarios/{u.id}"
        tocado = False
        if stats and not stats.get(MARCA):
            rend = stats.get("rendimiento_por_tema") or {}
            temas = stats.get("temas_test") or []
            if rend or temas:
                ops.update(ref, {
                    f"estadisticas.{OPOSICION}.rendimiento_por_tema_antes_2026": rend,
                    f"estadisticas.{OPOSICION}.temas_test_antes_2026": temas,
                    f"estadisticas.{OPOSICION}.rendimiento_por_tema": traducir_rendimiento(rend),
                    f"estadisticas.{OPOSICION}.temas_test": traducir_lista_temas(temas),
                    f"estadisticas.{OPOSICION}.{MARCA}": True,
                })
                res["stats"] += 1
                tocado = True
        elif stats.get(MARCA):
            res["ya_migrados"] += 1
        for t in db.collection("usuarios").document(u.id).collection("tests").where("oposicion", "==", OPOSICION).stream():
            x = t.to_dict() or {}
            if x.get(MARCA):
                continue
            # En el historial solo se traduce el bloque IV (los de III.1 se quedan: no se
            # puede decidir qué pregunta ya hecha era de Administración electrónica sin reescribir su historia).
            preguntas = x.get("preguntas") or []
            nuevas = [dict(p, tema_id=nuevo_tema_id(p.get("tema_id"), {}, {}, usar_clasificador=False))
                      if isinstance(p, dict) and (p.get("tema_id") or "").startswith("bloque_04-") else p
                      for p in preguntas]
            temas = x.get("temas") or []
            if nuevas != preguntas or traducir_lista_temas(temas) != temas:
                ops.update(f"{ref}/tests/{t.id}", {
                    "preguntas": nuevas,
                    "preguntas_tema_id_antes": [p.get("tema_id") if isinstance(p, dict) else None for p in preguntas],
                    "temas": traducir_lista_temas(temas), "temas_antes_2026": temas, MARCA: True,
                })
                res["tests"] += 1
                tocado = True
        for sub, clave in (("preguntas_falladas", "falladas"), ("preguntas_favoritas", "favoritas")):
            for d in db.collection("usuarios").document(u.id).collection(sub).where("oposicion", "==", OPOSICION).stream():
                x = d.to_dict() or {}
                if x.get(MARCA):
                    continue
                nuevo = nuevo_tema_id(x.get("tema_id"), x, mapa)
                if nuevo != x.get("tema_id"):
                    ops.update(f"{ref}/{sub}/{d.id}", {"tema_id": nuevo, "tema_id_antes": x.get("tema_id"), MARCA: True})
                    res[clave] += 1
                    tocado = True
        if tocado:
            res["usuarios"] += 1
    return res


def fase_historial(db, ops, mapa):
    n = 0
    for d in db.collection("temario_historial").where("oposicion", "==", OPOSICION).stream():
        x = d.to_dict() or {}
        if x.get(MARCA) or x.get("bloque_id") not in ("bloque_03", "bloque_04"):
            continue
        vieja = etiqueta(x["bloque_id"], x.get("tema_id", ""), x.get("chunk_id", ""))
        if vieja in mapa:
            b, t, s = mapa[vieja].split("-", 2)
        elif x["bloque_id"] == "bloque_04":
            t_n = MAPA_BLOQUE_IV.get(_tema_num(x["tema_id"]))
            b, t, s = "bloque_04", f"tema_{t_n:02d}", x.get("chunk_id", "")
        else:
            continue
        ops.update(f"temario_historial/{d.id}", {
            "bloque_id": b, "tema_id": t, "chunk_id": s, "tema_ruta": f"{OPOSICION}/{b}/{t}",
            "antes_2026": {"bloque_id": x["bloque_id"], "tema_id": x.get("tema_id"), "chunk_id": x.get("chunk_id"),
                           "tema_ruta": x.get("tema_ruta")}, MARCA: True,
        })
        n += 1
    return {"entradas_de_historial": n}


# --------------------------------------------------------------------------
# Orquestación
# --------------------------------------------------------------------------

def migrar(db, subir=False, forzar=False):
    bloque = db.collection(COL_TEMARIO).document("bloque_04").get()
    if bloque.exists and (bloque.to_dict() or {}).get(MARCA) and not forzar:
        raise SystemExit("❌ El bloque IV ya está migrado (marca programa_2026). Usa --deshacer si hay que revertir.")
    if subir:
        creada = hacer_backup(db)
        print("💾 Copia de seguridad creada." if creada else "💾 Ya existía la copia de seguridad: se usa como estado original.")
    original = leer_estado_original(db)
    ops = Operaciones(db)
    mapa, info_temario = fase_temario(db, ops, original)
    informe = {"temario": info_temario,
               "examenes_oficiales": fase_preguntas(db, ops, COL_EXAMENES, mapa),
               "banco_ia": fase_preguntas(db, ops, COL_BANCO, mapa),
               "usuarios": fase_usuarios(db, ops, mapa),
               "historial_fichas": fase_historial(db, ops, mapa),
               "operaciones": ops.resumen(), "modo": "SUBIR" if subir else "PREVIEW"}
    if subir:
        total = ops.aplicar()
        print(f"✅ {total} operaciones aplicadas.")
    return informe


def deshacer(db):
    meta = db.collection(COL_BACKUP).document("_meta").get()
    if not (meta.exists and (meta.to_dict() or {}).get("completo")):
        raise SystemExit("❌ No hay copia de seguridad completa: no se puede deshacer.")
    iv, temas_iv, iii1, tema_iii1 = leer_estado_original(db)
    ops = Operaciones(db)
    base = f"{COL_TEMARIO}/bloque_04/temas"
    for n in range(1, 14):
        t = f"tema_{n:02d}"
        for s in db.collection(COL_TEMARIO).document("bloque_04").collection("temas").document(t).collection("subbloques").stream():
            ops.delete(f"{base}/{t}/subbloques/{s.id}")
    for t, datos in temas_iv.items():
        ops.set(f"{base}/{t}", datos)
        for s, d in iv[t].items():
            ops.set(f"{base}/{t}/subbloques/{s}", d)
    base3 = f"{COL_TEMARIO}/bloque_03/temas/tema_01"
    ops.set(base3, tema_iii1)
    for s, d in iii1.items():
        ops.set(f"{base3}/subbloques/{s}", d)
    from google.cloud.firestore_v1 import DELETE_FIELD as borrar
    ops.update(f"{COL_TEMARIO}/bloque_04", {MARCA: borrar})
    for col in (COL_EXAMENES, COL_BANCO):
        for d in db.collection(col).where(MARCA, "==", True).stream():
            x = d.to_dict() or {}
            cambios = {"tema_id": x.get("tema_id_antes"), "tema_id_antes": borrar, MARCA: borrar}
            if "fichas_origen_antes" in x:
                cambios.update({"fichas_origen": x["fichas_origen_antes"], "fichas_origen_antes": borrar})
            if "fuentes_antes" in x:
                cambios.update({"fuentes": x["fuentes_antes"], "fuentes_antes": borrar})
            ops.update(f"{col}/{d.id}", cambios)
    for u in db.collection("usuarios").stream():
        ref = f"usuarios/{u.id}"
        stats = (((u.to_dict() or {}).get("estadisticas") or {}).get(OPOSICION)) or {}
        if stats.get(MARCA):
            ops.update(ref, {
                f"estadisticas.{OPOSICION}.rendimiento_por_tema": stats.get("rendimiento_por_tema_antes_2026") or {},
                f"estadisticas.{OPOSICION}.temas_test": stats.get("temas_test_antes_2026") or [],
                f"estadisticas.{OPOSICION}.{MARCA}": borrar,
                f"estadisticas.{OPOSICION}.rendimiento_por_tema_antes_2026": borrar,
                f"estadisticas.{OPOSICION}.temas_test_antes_2026": borrar,
            })
        for t in db.collection("usuarios").document(u.id).collection("tests").where(MARCA, "==", True).stream():
            x = t.to_dict() or {}
            antes = x.get("preguntas_tema_id_antes") or []
            preguntas = [dict(p, tema_id=antes[i]) if i < len(antes) and isinstance(p, dict) else p
                         for i, p in enumerate(x.get("preguntas") or [])]
            ops.update(f"{ref}/tests/{t.id}", {"preguntas": preguntas, "temas": x.get("temas_antes_2026") or [],
                                               "preguntas_tema_id_antes": borrar, "temas_antes_2026": borrar,
                                               MARCA: borrar})
        for sub in ("preguntas_falladas", "preguntas_favoritas"):
            for d in db.collection("usuarios").document(u.id).collection(sub).where(MARCA, "==", True).stream():
                ops.update(f"{ref}/{sub}/{d.id}", {"tema_id": (d.to_dict() or {}).get("tema_id_antes"),
                                                   "tema_id_antes": borrar, MARCA: borrar})
    for d in db.collection("temario_historial").where(MARCA, "==", True).stream():
        x = d.to_dict() or {}
        a = x.get("antes_2026") or {}
        ops.update(f"temario_historial/{d.id}", {"bloque_id": a.get("bloque_id"), "tema_id": a.get("tema_id"),
                                                 "chunk_id": a.get("chunk_id"), "tema_ruta": a.get("tema_ruta"),
                                                 "antes_2026": borrar, MARCA: borrar})
    total = ops.aplicar()
    print(f"↩️  {total} operaciones aplicadas (deshacer).")


def actualizar_archivos_de_examenes(carpeta="datos_examenes", escribir=True):
    """Reescribe con la numeración 2026 los mapas pregunta->tema de los exámenes
    oficiales de GACE (datos_examenes/gacel_*_temas.json), que son la fuente de
    verdad de etiquetar_temas_examenes_gace.py. Se ejecuta en el mismo commit que
    la migración, nunca antes (si no, un reetiquetado accidental desalinearía la BD).
    Devuelve {archivo: nº de preguntas cuyo tema cambia}."""
    import glob
    cambios = {}
    for tf in sorted(glob.glob(os.path.join(carpeta, "gacel_*_temas.json"))):
        qf = tf.replace("_temas.json", ".json")
        with open(qf, encoding="utf-8") as f:
            preguntas = json.load(f)
        if isinstance(preguntas, dict):
            preguntas = preguntas.get("preguntas", preguntas)
        por_numero = {str(p.get("numero")): p for p in preguntas}
        with open(tf, encoding="utf-8") as f:
            mapa = json.load(f)
        nuevo, n = {}, 0
        for numero, tema in mapa.items():
            n_tema = nuevo_tema_id(tema, por_numero.get(numero, {}), {})
            n += n_tema != tema
            nuevo[numero] = n_tema
        cambios[os.path.basename(tf)] = n
        if escribir and n:
            with open(tf, "w", encoding="utf-8") as f:
                json.dump(nuevo, f, ensure_ascii=False, indent=2)
                f.write("\n")
    return cambios


def _db():
    import firebase_admin
    from firebase_admin import credentials, firestore

    if not firebase_admin._apps:
        cred_json = os.getenv("FIREBASE_CREDENTIALS_JSON")
        if cred_json:
            cred = credentials.Certificate(json.loads(cred_json))
        else:
            cred = credentials.Certificate(os.getenv("FIREBASE_KEY_PATH", "clave-firebase.json"))
        firebase_admin.initialize_app(cred)
    return firestore.client()


def main():
    ap = argparse.ArgumentParser(description="Migrar GACE al programa oficial 2026.")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--preview", action="store_true")
    g.add_argument("--subir", action="store_true")
    g.add_argument("--deshacer", action="store_true")
    ap.add_argument("--forzar", action="store_true", help="Ignora la marca de bloque ya migrado (solo para reintentos).")
    args = ap.parse_args()
    db = _db()
    if args.deshacer:
        deshacer(db)
        return
    informe = migrar(db, subir=args.subir, forzar=args.forzar)
    with open(SALIDA, "w", encoding="utf-8") as f:
        json.dump(informe, f, ensure_ascii=False, indent=2, default=str)
    print(json.dumps(informe, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    sys.exit(main())
