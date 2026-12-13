"""Justicia — Cuerpo de Tramitación Procesal: temario oficial (Orden PJC/1549/2025). Ver justicia_comun.py."""
from especificaciones_temario import justicia_comun as c

COLECCION = "Temario Tramitación Procesal"
TEMAS, BLOQUES = c.construir("TRAMITACION", c.TRAMITACION, c.BLOQUES_TRAMITACION, COLECCION)
