"""Contador anónimo de pruebas sin registro (la demo y los artículos de examen
que se contestan). Un documento por día en `pruebas_visitantes` con números por
oposición; no se guarda ni la IP, ni un identificador, ni las respuestas."""
import logging
from datetime import datetime, timedelta

from firebase_admin import firestore

from oposiciones import OPOSICIONES, es_oculta, oposicion_valida

logger = logging.getLogger(__name__)

COLECCION = "pruebas_visitantes"
ORIGENES = ("demo", "articulo")
PASOS = ("empezada", "terminada")


def contar_prueba_visitante(db, origen, paso, oposicion):
    """Suma uno. False si los datos no son los esperados."""
    if origen not in ORIGENES or paso not in PASOS or not isinstance(oposicion, str):
        return False
    if not oposicion_valida(oposicion) or es_oculta(oposicion):
        return False
    try:
        dia = datetime.utcnow().strftime("%Y-%m-%d")
        db.collection(COLECCION).document(dia).set({f"{origen}_{paso}_{oposicion}": firestore.Increment(1)}, merge=True)
    except Exception:
        logger.warning("No se pudo contar una prueba sin registro", exc_info=True)
    return True


def resumen_semana(db):
    """Frase para el informe semanal con los últimos 7 días."""
    total = {}
    for i in range(7):
        dia = (datetime.utcnow() - timedelta(days=i)).strftime("%Y-%m-%d")
        for clave, n in (db.collection(COLECCION).document(dia).get().to_dict() or {}).items():
            total[clave] = total.get(clave, 0) + int(n)

    def _suma(origen, paso):
        return sum(total.get(f"{origen}_{paso}_{op}", 0) for op in OPOSICIONES)

    por_oposicion = {op: sum(total.get(f"{o}_empezada_{op}", 0) for o in ORIGENES) for op in OPOSICIONES}
    detalle = ", ".join(f"{op} {n}" for op, n in sorted(por_oposicion.items(), key=lambda x: -x[1]) if n)
    return (f"Pruebas sin registro (7 días): demo {_suma('demo', 'empezada')} empezadas y {_suma('demo', 'terminada')} terminadas; "
            f"artículos de examen {_suma('articulo', 'empezada')} empezadas y {_suma('articulo', 'terminada')} terminadas"
            f"{f' ({detalle})' if detalle else ''}.")
