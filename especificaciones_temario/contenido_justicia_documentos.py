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

# Lote 2 (13-12-2026): documentos oficiales que no están en la legislación consolidada del BOE o se publican solo
# en EUR-Lex. Los JSON los genera `construir_documentos_lote2.py` a partir de los PDF oficiales (texto íntegro, solo
# se limpia la maquetación). La `fuente` de cada ficha cita el documento real.
INSTRUCCIONES_CGPJ_INFORMATICA = json.load(open(os.path.join(_AQUI, "instrucciones_cgpj_informatica.json"), encoding="utf-8"))
_REG_UE = json.load(open(os.path.join(_AQUI, "reglamentos_ue_justicia.json"), encoding="utf-8"))
REGLAMENTO_CE_1896_2006 = _REG_UE["REGLAMENTO_CE_1896"]    # proceso monitorio europeo
REGLAMENTO_CE_805_2004 = _REG_UE["REGLAMENTO_CE_805"]      # título ejecutivo europeo
REGLAMENTO_UE_1215_2012 = _REG_UE["REGLAMENTO_UE_1215"]    # Bruselas I bis
PLAN_TRANSPARENCIA_JUDICIAL = json.load(open(os.path.join(_AQUI, "plan_transparencia_judicial.json"), encoding="utf-8"))
RESOLUCION_JORNADA_AGE = json.load(open(os.path.join(_AQUI, "resolucion_jornada_age.json"), encoding="utf-8"))
_DGSJFP = json.load(open(os.path.join(_AQUI, "instrucciones_dgsjfp.json"), encoding="utf-8"))
INS_RC_2021 = _DGSJFP["BOE-A-2021-15391"]
INS_MATRIMONIO_NOTARIOS = _DGSJFP["BOE-A-2021-9326"]
INS_MINISTERIO_FISCAL = _DGSJFP["BOE-A-2021-12124"]
INS_OPCION_NACIONALIDAD = _DGSJFP["BOE-A-2022-17470"]
INS_SIN_VIDA = _DGSJFP["BOE-A-2023-18146"]
INS_TRASLADO = _DGSJFP["BOE-A-2025-15712"]
INS_CONSULARES = _DGSJFP["BOE-A-2026-1640"]
