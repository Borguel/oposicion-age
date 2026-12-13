"""Documentos OFICIALES de Justicia que no están en la legislación consolidada del BOE y se cargan como
fichas «propias» con su fuente real (la ficha no se presenta como contenido original de la plataforma)."""
import json
import os

_AQUI = os.path.dirname(os.path.abspath(__file__))

# Carta de Derechos de los Ciudadanos ante la Justicia (Congreso de los Diputados, 16-04-2002): texto íntegro
# extraído del PDF oficial de la Sede Judicial Electrónica del Ministerio de Justicia (41 derechos).
CARTA_DERECHOS = json.load(open(os.path.join(_AQUI, "carta_derechos_justicia.json"), encoding="utf-8"))
