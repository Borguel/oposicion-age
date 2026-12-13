"""Justicia — Cuerpo de Gestión Procesal: temario oficial (Orden PJC/1549/2025). Ver justicia_comun.py."""
from especificaciones_temario import justicia_comun as c

COLECCION = "Temario Gestión Procesal"
TEMAS, BLOQUES = c.construir("GESTION", c.GESTION, c.BLOQUES_GESTION, COLECCION)
