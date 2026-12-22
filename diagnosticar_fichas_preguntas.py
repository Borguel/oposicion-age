"""DIAGNÓSTICO de solo lectura: para unas fichas del temario, muestra su texto y las preguntas del banco de IA que las tienen como origen
(`fichas_origen`). Sirve para decidir qué hacer con una ficha «solo notas» que alguna pregunta usa como origen.

USO:  python diagnosticar_fichas_preguntas.py OPOSICION bloque_03/tema_02/sub_div_003[,otra/ficha/…]
No escribe nada en Firestore.
"""
import sys

import cargar_temario_gace_iii1 as base
from banco_preguntas_ia import coleccion_banco_preguntas
from oposiciones import OPOSICIONES


def main():
    if len(sys.argv) != 3 or sys.argv[1] not in OPOSICIONES:
        sys.exit("Uso: diagnosticar_fichas_preguntas.py OPOSICION bloque/tema/sub[,bloque/tema/sub…]")
    clave = sys.argv[1]
    db = base._db()
    if db is None:
        sys.exit("Sin credenciales de Firebase.")
    coleccion = OPOSICIONES[clave]["coleccion_temario"]
    for ruta in [r.strip() for r in sys.argv[2].split(",") if r.strip()]:
        bloque, tema, sub = ruta.split("/")
        snap = db.collection(coleccion).document(bloque).collection("temas").document(tema).collection("subbloques").document(sub).get()
        datos = snap.to_dict() or {}
        texto = datos.get("texto") or ""
        print(f"=== {clave} {ruta}: existe={snap.exists} título={datos.get('titulo')!r} caracteres={len(texto)}")
        print("    texto:", texto[:500].replace("\n", " | "))
        etiqueta = f"{bloque}-{tema}-{sub}"
        n = 0
        for doc in db.collection(coleccion_banco_preguntas(clave)).where("fichas_origen", "array_contains", etiqueta).stream():
            d = doc.to_dict() or {}
            n += 1
            print(f"  - pregunta {doc.id}: revision_pendiente={d.get('revision_pendiente')} tipo={d.get('tipo_pregunta')} tema={d.get('tema_id')}")
            print("      enunciado:", str(d.get("pregunta"))[:300])
            print("      correcta:", d.get("respuesta_correcta"), "| opciones:", str(d.get("opciones"))[:300])
            print("      fuentes:", [(f.get("norma"), f.get("articulo"), f.get("ficha")) for f in d.get("fuentes") or []])
            print("      explicación:", str(d.get("explicacion"))[:300])
        print(f"    -> {n} preguntas del banco usan esta ficha")


if __name__ == "__main__":
    main()
