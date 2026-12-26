"""Revisa la forma de lo que los usuarios han guardado (tests, nombres de archivo, ids...). Solo imprime RECUENTOS: ni correos, ni ids,
ni textos, porque el registro de la tarea no debe llevar datos de nadie.

USO:  python revisar_datos_guardados.py                    # solo lectura
      python revisar_datos_guardados.py --quitar-correos   # además borra el campo "email" de pruebas_gratuitas_concedidas (la huella
                                                           # que hace de id se conserva, así que la marca sigue funcionando)
"""
import argparse
import collections
import re
from datetime import datetime, timedelta, timezone

from saneado_entrada import id_seguro, imagen_segura

# Marcado con capacidad de ejecutar algo. Una pregunta legítima no lo lleva; un PDF de informática podría citarlo como ejemplo.
ACTIVO = re.compile(r"<\s*(script|iframe|object|embed|svg|img)\b|\bon(error|load|click|mouseover|focus|toggle)\s*=|javascript:", re.IGNORECASE)
LETRA = re.compile(r"[A-Ha-h]")
CAMPOS_PREGUNTAS = ("preguntas", "contenido", "tarjetas")
COLECCIONES = ("tests", "tests_pdf", "tarjetas_pdf", "documentos", "preguntas_favoritas", "preguntas_falladas", "esquemas",
               "resumenes_pdf", "esquemas_pdf")
# El texto íntegro de los PDF no se lee: siempre se muestra como texto y pesa mucho.
CAMPOS = ("tipo", "oposicion", "temas", "pagina_origen", "nombre_archivo", "titulo", "carpeta", "preguntas", "contenido", "tarjetas",
          "pregunta", "opciones", "imagen", "explicacion", "tema_id")


def senales_pregunta(p):
    if not isinstance(p, dict):
        return
    opciones = p.get("opciones")
    if isinstance(opciones, dict) and any(not LETRA.fullmatch(str(k)) for k in opciones):
        yield "letra de opción anómala"
    if p.get("imagen") and not imagen_segura(p["imagen"]):
        yield "imagen que no es de la web"
    if ACTIVO.search(str(p)):
        yield "texto con marcado activo en preguntas"


def senales_documento(id_doc, datos):
    """Señales (sin repetir) de un documento guardado por un usuario."""
    salida = set()
    if not id_seguro(id_doc):
        salida.add("id anómalo")
    for campo in ("tipo", "oposicion", "nombre_archivo", "titulo", "carpeta", "tema_id", "pagina_origen"):
        valor = str(datos.get(campo) or "")
        if ACTIVO.search(valor) or (campo != "titulo" and re.search(r"[<>\"]", valor)):
            salida.add(f"{campo} con caracteres de marcado")
    if any(re.search(r"[<>\"]", str(t)) for t in datos.get("temas") or []):
        salida.add("temas con caracteres de marcado")
    salida.update(senales_pregunta(datos))
    for campo in CAMPOS_PREGUNTAS:
        if isinstance(datos.get(campo), list):
            for p in datos[campo]:
                salida.update(senales_pregunta(p))
    return salida


def revisar(db):
    leidos, senales, cuentas = collections.Counter(), collections.Counter(), set()
    # list_documents ve también cuentas cuyo documento ya no existe pero conservan subcolecciones.
    for ref in db.collection("usuarios").list_documents():
        leidos["cuentas"] += 1
        for nombre in COLECCIONES:
            for doc in ref.collection(nombre).select(CAMPOS).stream():
                leidos[nombre] += 1
                for s in senales_documento(doc.id, doc.to_dict() or {}):
                    senales[f"{nombre}: {s}"] += 1
                    cuentas.add(ref.id)
    return leidos, senales, len(cuentas)


def describir_marcado(texto):
    """Qué lleva dentro un texto con marcado: etiquetas, eventos, funciones y dominios a los que apunta (sin mostrar el texto)."""
    texto = str(texto or "")
    return {
        "caracteres": len(texto),
        "etiquetas": sorted(set(re.findall(r"<\s*([a-zA-Z]+)", texto)))[:10],
        "eventos": sorted(set(re.findall(r"\b(on[a-z]+)\s*=", texto, re.IGNORECASE)))[:10],
        "funciones": sorted(set(re.findall(r"\b(alert|prompt|confirm|print|fetch|eval|atob|import|XMLHttpRequest|sendBeacon|cookie|indexedDB|localStorage)\b",
                                          texto)))[:10],
        "dominios": sorted(set(re.findall(r"(?:https?:)?//([\w.-]+)", texto)))[:10],
    }


def detallar(db):
    """Contexto de cada documento con marcado, sin identificar la cuenta: tipo de cuenta, fechas y actividad posterior en el panel."""
    from firebase_admin import auth
    acciones = [d.to_dict() or {} for d in db.collection("admin_auditoria").stream()]
    for ref in db.collection("usuarios").list_documents():
        for nombre in ("documentos", "resumenes_pdf", "esquemas_pdf", "tests_pdf", "tarjetas_pdf"):
            for doc in ref.collection(nombre).select(("nombre_archivo", "titulo", "fecha", "fecha_subida", "num_paginas")).stream():
                d = doc.to_dict() or {}
                if not ACTIVO.search(f"{d.get('nombre_archivo')} {d.get('titulo')}"):
                    continue
                fecha = str(d.get("fecha_subida") or d.get("fecha"))[:16]
                print(f"DETALLE {nombre} {fecha} páginas={d.get('num_paginas')} nombre={describir_marcado(d.get('nombre_archivo'))} "
                      f"título={describir_marcado(d.get('titulo'))}")
                try:
                    u = auth.get_user(ref.id)
                    claims = u.custom_claims or {}
                    tipo = "administrador" if claims.get("admin") is True else "equipo" if claims.get("permisos") else "cliente"
                    alta = str(datetime.fromtimestamp(u.user_metadata.creation_timestamp / 1000, timezone.utc))[:16]
                    print(f"DETALLE cuenta: {tipo} | alta {alta} | proveedores {[p.provider_id for p in u.provider_data]} | "
                          f"verificada {u.email_verified} | bloqueada {u.disabled}")
                except auth.UserNotFoundError:
                    print("DETALLE cuenta: ya no existe")
                despues = collections.Counter(a.get("accion") for a in acciones if fecha <= str(a.get("fecha")) < _mas_dias(fecha, 14))
                print("DETALLE acciones del panel en los 14 días siguientes:", dict(despues))


def _mas_dias(fecha, dias):
    return (datetime.fromisoformat(fecha) + timedelta(days=dias)).isoformat()


def quitar_correos(db, aplicar):
    con_correo = [d.reference for d in db.collection("pruebas_gratuitas_concedidas").stream() if "email" in (d.to_dict() or {})]
    if aplicar:
        from firebase_admin import firestore
        for ref in con_correo:
            ref.update({"email": firestore.DELETE_FIELD})
    return len(con_correo)


def administradores():
    from firebase_admin import auth
    total = collections.Counter()
    for u in auth.list_users().iterate_all():
        claims = u.custom_claims or {}
        total["administradores"] += claims.get("admin") is True
        total["cuentas con permisos parciales"] += bool(claims.get("permisos")) and claims.get("admin") is not True
    return total


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quitar-correos", action="store_true")
    ap.add_argument("--detalle", action="store_true", help="contexto de los documentos con marcado (sin identificar la cuenta)")
    args = ap.parse_args()
    from diagnosticar_usuario import conectar_firestore
    db = conectar_firestore()
    if args.detalle:
        detallar(db)
        return
    leidos, senales, cuentas = revisar(db)
    print("Leído:", dict(leidos))
    print("Señales:", dict(senales) or "ninguna", "| cuentas distintas:", cuentas)
    print("Equipo:", dict(administradores()))
    cambios = collections.Counter()
    for doc in db.collection("admin_auditoria").where("accion", "in", ["admin_dar", "admin_quitar", "usuario_roles", "usuario_eliminar"]).stream():
        d = doc.to_dict() or {}
        cambios[f"{d.get('accion')} {str(d.get('fecha'))[:7]}"] += 1
    print("Cambios de permisos y bajas hechos desde el panel, por mes:", dict(sorted(cambios.items())) or "ninguno")
    n = quitar_correos(db, args.quitar_correos)
    print(f"Marcas de prueba gratuita con correo: {n}", "-> correo borrado" if args.quitar_correos else "(vista previa: no se ha tocado nada)")


if __name__ == "__main__":
    main()
