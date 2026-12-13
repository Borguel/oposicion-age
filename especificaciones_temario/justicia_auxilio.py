"""Justicia — Cuerpo de Auxilio Judicial: temario oficial (Orden PJC/1549/2025). Ver justicia_comun.py."""
from especificaciones_temario import justicia_comun as c

COLECCION = "Temario Auxilio Judicial"
TEMAS, BLOQUES = c.construir("AUXILIO", c.AUXILIO, c.BLOQUES_AUXILIO, COLECCION)
