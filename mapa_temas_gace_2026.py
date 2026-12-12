"""Equivalencia entre la numeración de temas de GACE que usa hoy la app y la
del programa oficial de la convocatoria 2026 (Anexo VII, BOE-A-2026-24839).

SOLO DATOS Y UNA FUNCIÓN PURA: no toca Firestore. Lo usan el inventario de
impacto (`inventario_temas_gace.py`) y, más adelante, la migración.

Solo cambia el bloque IV (Derecho administrativo general), que sigue teniendo
13 temas pero reagrupados:

  oficial 1  = app 1 (fuentes) + app 2 (la ley)       <- se fusionan
  oficial 2  = app 3 (reglamento, principios, tratados)
  oficial 3..11 = app 4..12
  oficial 12 = NUEVO: Administración electrónica + asistentes de IA
  oficial 13 = app 13 (contencioso)

El tema III.1 pierde la Administración electrónica (pasa al nuevo IV.12); no
cambia su número. Los demás bloques (I, II, III.2-10, V, VI) no cambian.

Los ids de tema que guardan las preguntas y el historial tienen el formato
"bloque_04-tema_12" (bloque, guion, tema).
"""

# tema viejo del bloque IV -> tema nuevo del bloque IV
MAPA_BLOQUE_IV = {
    1: 1, 2: 1,
    3: 2, 4: 3, 5: 4, 6: 5, 7: 6, 8: 7, 9: 8, 10: 9, 11: 10, 12: 11,
    13: 13,
}
TEMA_NUEVO_IA = 12  # no tiene equivalente antiguo

# Normas de las fichas de GACE III.1 que pasan al nuevo IV.12 (Administración
# electrónica). El resto de fichas de III.1 se queda donde está.
NORMAS_III1_A_IV12 = ("Real Decreto 4/2010", "Real Decreto 203/2021", "Orden HAP/1949/2014")


def _partir(tema_id):
    bloque, tema = tema_id.split("-", 1)
    return bloque, int(tema.split("_")[1])


def traducir_tema_id(tema_id):
    """"bloque_04-tema_03" (numeración actual) -> "bloque_04-tema_02"
    (oficial 2026). Cualquier otro tema se devuelve igual. Las preguntas
    de III.1 sobre Administración electrónica NO se pueden traducir solo por
    su id (hay que mirar la pregunta): ver `inventario_temas_gace.py`."""
    if not tema_id or "-" not in tema_id:
        return tema_id
    bloque, n = _partir(tema_id)
    if bloque == "bloque_04" and n in MAPA_BLOQUE_IV:
        return f"bloque_04-tema_{MAPA_BLOQUE_IV[n]:02d}"
    return tema_id


def es_ficha_de_admin_electronica(titulo_ficha):
    return any((titulo_ficha or "").startswith(n) for n in NORMAS_III1_A_IV12)
