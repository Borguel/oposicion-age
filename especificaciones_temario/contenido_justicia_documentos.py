"""Documentos OFICIALES de Justicia que no están en la legislación consolidada del BOE y se cargan como
fichas «propias» con su fuente real (la ficha no se presenta como contenido original de la plataforma)."""
import json
import os

_AQUI = os.path.dirname(os.path.abspath(__file__))

# Carta de Derechos de los Ciudadanos ante la Justicia (Congreso de los Diputados, 16-04-2002): texto íntegro
# extraído del PDF oficial de la Sede Judicial Electrónica del Ministerio de Justicia (41 derechos).
CARTA_DERECHOS = json.load(open(os.path.join(_AQUI, "carta_derechos_justicia.json"), encoding="utf-8"))

# Reglamento 3/1995 de los Jueces de Paz (CGPJ): el BOE solo ofrece el PDF escaneado de 1995 (sin texto
# consolidado), así que el articulado se ha transcrito leyendo las imágenes del BOE y aplicando la corrección
# de errores BOE-A-1996-3685 (art. 23).
REGLAMENTO_JUECES_DE_PAZ = json.load(open(os.path.join(_AQUI, "reglamento_3_1995_jueces_paz.json"), encoding="utf-8"))
