"""Vigilancia automática del BOE: dos cosas distintas que comparten la
misma API pública y el mismo ciclo diario (ver blueprints/tareas_programadas.py
-> POST /tareas/vigilar-boe), pero que generan colas de revisión separadas
en el panel de admin -- NUNCA se publica nada solo, el dueño siempre da el
OK desde /admin/ antes de que llegue a un usuario real o al temario:

1. detectar_cambios_leyes_vigiladas: leyes troncales del temario que el BOE
   ha modificado desde la última vez -> propuesta de "elimina este texto,
   añade este otro" en la colección cambios_temario_propuestos (ver
   generador_diff_temario.py para cómo se redacta esa propuesta).
2. detectar_avisos_oficiales: publicaciones del BOE relevantes para AGE,
   GACE o Auxiliar (convocatorias, listas de admitidos/excluidos, fechas de
   examen...) -> aviso en avisos_oficiales. Revisa también días anteriores
   sin ejecución (backfill acotado, ver _DIAS_MAX_BACKFILL) y usa la IA como
   segunda pasada para títulos que no nombran ningún cuerpo literalmente
   pero sí términos genéricos de Administración/empleo público (ver
   _clasificar_relevancia_temario_con_ia) -- caso real que motivó esto: el
   RD 606/2026 modificó el temario de las 3 oposiciones sin nombrar ningún
   cuerpo en su título.

API usada, sin clave y solo GET (https://www.boe.es/datosabiertos/):
- legislacion-consolidada/id/{id}/metadatos -> fecha_actualizacion de la ley.
- legislacion-consolidada/id/{id}/texto/indice -> lista de bloques (~artículos).
- legislacion-consolidada/id/{id}/texto/bloque/{id_bloque} -> texto de ese
  bloque con su historial de versiones (fecha_publicacion + texto de cada una).
- boe/sumario/{AAAAMMDD} -> sumario diario (para los avisos oficiales).

IMPORTANTE (ver plan de esta entrega): esta API no se ha podido probar en
bruto desde el entorno de desarrollo de este proyecto (proxy que bloquea
boe.es). El formato exacto de la respuesta se ha documentado a partir de la
documentación pública del BOE, no de una llamada real verificada byte a
byte -- por eso _buscar_clave() busca las claves por NOMBRE en cualquier
nivel de anidamiento en vez de asumir una ruta fija, y por eso conviene una
llamada de humo real antes de fiarse del todo en producción."""
import json
import logging
import os
import random
import re
import time
from datetime import datetime, timedelta
from urllib.parse import urlparse

import requests
from defusedxml import ElementTree as ET  # XML del BOE: sin entidades externas ni expansión de entidades

from deepseek_utils import call_deepseek_api, buscar_web_deepseek
from email_utils import enviar_email_alerta_cambios_temario_aplicados
from oposiciones import OPOSICIONES

logger = logging.getLogger(__name__)

# El índice de una ley trae bloques de artículo ("a1", "a2"...) MEZCLADOS con
# disposiciones (transitorias "dt*", derogatorias "dd*", finales "df*",
# preámbulo "pr"...). Confirmado en producción: /texto/bloque/{id} devuelve
# 400 para esos ids de disposición -- y da igual, porque el temario nunca
# está anclado a una "disposición", solo a "Artículo N." (ver
# generador_preguntas_verificado._PATRON_ARTICULO), así que no hace falta
# pedirlas: se descartan aquí, antes de llamar a la API por cada una.
_PATRON_ID_BLOQUE_ARTICULO = re.compile(r"^a\d")

# Problemas de la ÚLTIMA ejecución de la vigilancia (API del BOE caída, artículos
# ilegibles...). El endpoint del cron lo vacía antes de empezar y lo consulta
# al final para llevar la cuenta de días seguidos con problemas y avisar al
# dueño: sin esto, un BOE caído se veía igual que "hoy no hay novedades".
PROBLEMAS_EJECUCION = []


def _registrar_problema(texto):
    PROBLEMAS_EJECUCION.append(texto)


_BASE_URL = "https://www.boe.es/datosabiertos/api"
_TIMEOUT_SEGUNDOS = 15
# Artículos seguidos que pueden fallar antes de dar por caída la lectura de
# una ley (ver detectar_cambios_leyes_vigiladas).
_FALLOS_SEGUIDOS_MAX_BLOQUES = 5
# Tope del texto oficial del artículo que se guarda con cada propuesta.
_MAX_CHARS_TEXTO_VIGENTE_GUARDADO = 8000

# Leyes troncales vigiladas para detectar cambios en el temario. Lista
# curada a mano a propósito (no hay forma fiable de deducir automáticamente
# a qué ley de BOE corresponde cada chunk de temario, que solo guarda un
# título libre) -- se amplía añadiendo una entrada nueva aquí, sin tocar
# nada de la lógica de abajo.
#
# bloque_tema: en qué sitios del temario (oposición, bloque_id, tema_id) se
# debe buscar el artículo afectado cuando esta ley cambia -- confirmado
# contra los títulos reales de Firestore (workflow "Listar temas vacíos del
# temario", que además de temas vacíos imprime bloque_id/tema_id + título de
# las 3 colecciones). ¡Ojo! Hasta esta revisión, el TREBEP estaba mal
# ubicado en bloque_01/tema_01 en las 3 oposiciones -- ese tema es en
# realidad "la Constitución Española", no el TREBEP -- así que llevaba
# tiempo vigilando el tema equivocado. Ya corregido abajo.
#
# Todos los BOE-A de esta lista están verificados contra los "Códigos
# electrónicos" oficiales del BOE -- "Normativa para ingreso en el Cuerpo
# de Gestión de la Administración Civil del Estado" (código 443, GACE),
# "...en el Cuerpo General Administrativo..." (código 442, AGE) y "...en el
# Cuerpo General Auxiliar..." (código 435, Auxiliar; este último ya se
# había usado antes para cargar el Bloque I de Auxiliar). Los 3 PDF están
# en la raíz del repo, edición actualizada entre mayo y junio de 2026. Cada
# uno trae el sumario oficial completo de las normas del temario de esa
# oposición y el texto consolidado de cada una con su propia "Referencia:
# BOE-A-..." -- de ahí se han extraído y contrastado uno a uno los BOE-A de
# abajo (no de memoria, como en una revisión anterior de este archivo).
# Aun así, esta lista NO agota el temario entero: cubre las leyes troncales
# de mayor peso identificadas hasta ahora, no cada Orden/Resolución menor
# que también aparece en el código. Si alguna referencia fuera incorrecta
# de todos modos, el efecto sigue siendo inofensivo: obtener_metadatos_ley()
# simplemente no encuentra la ley y esa entrada no genera nunca ninguna
# propuesta (nunca lanza excepción ni rompe el resto).
LEYES_VIGILADAS = {
    "BOE-A-1985-16660": {
        "nombre": "Ley Orgánica 11/1985",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("GACE", "bloque_05", "tema_08"),
        ],
    },
    "BOE-A-2003-23186": {
        "nombre": "Ley 58/2003",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("GACE", "bloque_06", "tema_07"),
        ],
    },
    "BOE-A-1989-8508": {
        "nombre": "Ley 8/1989",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("GACE", "bloque_06", "tema_07"),
        ],
    },
    "BOE-A-1982-5196": {
        "nombre": "Reglamento del Congreso de los Diputados",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("AGE", "bloque_01", "tema_03"), ("GACE", "bloque_01", "tema_05"),
        ],
    },
    "BOE-A-1994-10830": {
        "nombre": "Reglamento del Senado",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("AGE", "bloque_01", "tema_03"), ("GACE", "bloque_01", "tema_05"),
        ],
    },
    "BOE-A-1889-4763": {
        "nombre": "Código Civil",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("AGE", "bloque_03", "tema_01"), ("GACE", "bloque_04", "tema_01"), ("GACE", "bloque_04", "tema_02"),
        ],
    },
    "BOE-A-1985-7820": {
        "nombre": "Real Decreto 598/1985",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("AGE", "bloque_04", "tema_06"), ("GACE", "bloque_05", "tema_05"),
        ],
    },
    "BOE-A-1987-12636": {
        "nombre": "Real Decreto Legislativo 670/1987",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("AGE", "bloque_04", "tema_07"), ("GACE", "bloque_05", "tema_09"),
        ],
    },
    "BOE-A-2019-7414": {
        "nombre": "IV Convenio Único",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("AGE", "bloque_04", "tema_08"), ("GACE", "bloque_05", "tema_07"),
        ],
    },
    "BOE-A-1992-19493": {
        "nombre": "Orden de 30 de julio de 1992",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("AGE", "bloque_05", "tema_04"), ("GACE", "bloque_06", "tema_08"),
        ],
    },
    "BOE-A-1987-12158": {
        "nombre": "Real Decreto 640/1987",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("AGE", "bloque_05", "tema_05"), ("GACE", "bloque_06", "tema_06"),
        ],
    },
    "BOE-A-2015-11719": {
        "nombre": "Real Decreto Legislativo 5/2015, Estatuto Básico del Empleado Público (TREBEP)",
        "bloque_tema": [
            ("GACE", "bloque_05", "tema_01"), ("GACE", "bloque_05", "tema_02"), ("GACE", "bloque_05", "tema_03"), ("GACE", "bloque_05", "tema_04"),
            ("GACE", "bloque_05", "tema_05"), ("GACE", "bloque_05", "tema_08"), ("AUXILIAR", "bloque_01", "tema_13"), ("AUXILIAR", "bloque_01", "tema_14"),
            ("AGE", "bloque_04", "tema_01"), ("AGE", "bloque_04", "tema_02"), ("AGE", "bloque_04", "tema_03"), ("AGE", "bloque_04", "tema_04"),
            ("AGE", "bloque_04", "tema_05"), ("AGE", "bloque_04", "tema_06"), ("AGE", "bloque_04", "tema_08"), ("AGE", "bloque_05", "tema_04"),
            ("GACE", "bloque_05", "tema_06"), ("GACE", "bloque_05", "tema_07"), ("GACE", "bloque_06", "tema_08"),
        ],
    },
    "BOE-A-2015-10566": {
        "nombre": "Ley 40/2015, de Régimen Jurídico del Sector Público (LRJSP)",
        "bloque_tema": [
            ("GACE", "bloque_01", "tema_08"), ("GACE", "bloque_01", "tema_09"), ("GACE", "bloque_04", "tema_01"), ("GACE", "bloque_04", "tema_03"),
            ("GACE", "bloque_04", "tema_04"), ("GACE", "bloque_04", "tema_06"), ("GACE", "bloque_04", "tema_08"), ("GACE", "bloque_04", "tema_10"),
            ("AUXILIAR", "bloque_01", "tema_08"), ("AUXILIAR", "bloque_01", "tema_11"), ("AUXILIAR", "bloque_02", "tema_04"), ("AGE", "bloque_01", "tema_08"),
            ("AGE", "bloque_02", "tema_03"), ("AGE", "bloque_03", "tema_03"), ("AGE", "bloque_03", "tema_06"),
        ],
    },
    "BOE-A-2015-10565": {
        "nombre": "Ley 39/2015, del Procedimiento Administrativo Común de las Administraciones Públicas (LPACAP)",
        "bloque_tema": [
            ("GACE", "bloque_04", "tema_03"), ("GACE", "bloque_04", "tema_09"), ("GACE", "bloque_04", "tema_10"), ("GACE", "bloque_04", "tema_11"),
            ("AUXILIAR", "bloque_01", "tema_11"), ("AUXILIAR", "bloque_02", "tema_01"), ("AUXILIAR", "bloque_02", "tema_03"), ("AUXILIAR", "bloque_02", "tema_04"),
            ("AGE", "bloque_02", "tema_01"), ("AGE", "bloque_02", "tema_02"), ("AGE", "bloque_02", "tema_03"), ("AGE", "bloque_03", "tema_01"),
            ("AGE", "bloque_03", "tema_02"), ("AGE", "bloque_03", "tema_03"), ("AGE", "bloque_03", "tema_06"), ("GACE", "bloque_04", "tema_01"),
            ("GACE", "bloque_04", "tema_02"),
        ],
    },
    "BOE-A-2017-12902": {
        "nombre": "Ley 9/2017, de Contratos del Sector Público (LCSP)",
        "bloque_tema": [
            ("GACE", "bloque_04", "tema_04"), ("GACE", "bloque_04", "tema_05"), ("AGE", "bloque_03", "tema_04"), ("AGE", "bloque_05", "tema_06"),
        ],
    },
    "BOE-A-2013-12887": {
        "nombre": "Ley 19/2013, de transparencia, acceso a la información pública y buen gobierno",
        "bloque_tema": [
            ("GACE", "bloque_03", "tema_07"), ("AUXILIAR", "bloque_01", "tema_07"), ("AGE", "bloque_01", "tema_07"),
        ],
    },
    "BOE-A-1981-10325": {
        "nombre": "Ley Orgánica 3/1981, del Defensor del Pueblo",
        "bloque_tema": [
            ("GACE", "bloque_01", "tema_02"), ("AGE", "bloque_01", "tema_01"),
        ],
    },
    "BOE-A-1979-23709": {
        "nombre": "Ley Orgánica 2/1979, del Tribunal Constitucional",
        "bloque_tema": [
            ("GACE", "bloque_01", "tema_03"), ("AUXILIAR", "bloque_01", "tema_02"), ("AGE", "bloque_01", "tema_01"),
        ],
    },
    "BOE-A-1997-25336": {
        "nombre": "Ley 50/1997, del Gobierno",
        "bloque_tema": [
            ("GACE", "bloque_01", "tema_06"), ("AUXILIAR", "bloque_01", "tema_05"), ("AGE", "bloque_01", "tema_05"), ("AGE", "bloque_03", "tema_01"),
            ("GACE", "bloque_04", "tema_02"),
        ],
    },
    "BOE-A-1985-12666": {
        "nombre": "Ley Orgánica 6/1985, del Poder Judicial",
        "bloque_tema": [
            ("GACE", "bloque_01", "tema_07"), ("AUXILIAR", "bloque_01", "tema_04"), ("AGE", "bloque_01", "tema_04"),
        ],
    },
    "BOE-A-1985-5392": {
        "nombre": "Ley 7/1985, Reguladora de las Bases del Régimen Local (LRBRL)",
        "bloque_tema": [
            ("GACE", "bloque_01", "tema_11"), ("AUXILIAR", "bloque_01", "tema_09"), ("AGE", "bloque_01", "tema_10"), ("AGE", "bloque_03", "tema_05"),
            ("GACE", "bloque_04", "tema_06"),
        ],
    },
    "BOE-A-2000-544": {
        "nombre": "Ley Orgánica 4/2000, sobre derechos y libertades de los extranjeros en España",
        "bloque_tema": [
            ("GACE", "bloque_03", "tema_06"),
        ],
    },
    "BOE-A-2018-16673": {
        "nombre": "Ley Orgánica 3/2018, de Protección de Datos Personales y garantía de los derechos digitales (LOPDGDD)",
        "bloque_tema": [
            ("GACE", "bloque_03", "tema_08"), ("AUXILIAR", "bloque_01", "tema_12"), ("AGE", "bloque_02", "tema_04"),
        ],
    },
    "BOE-A-2007-6115": {
        "nombre": "Ley Orgánica 3/2007, para la igualdad efectiva de mujeres y hombres",
        "bloque_tema": [
            ("GACE", "bloque_03", "tema_09"), ("AUXILIAR", "bloque_01", "tema_16"), ("AGE", "bloque_03", "tema_07"),
        ],
    },
    "BOE-A-2004-21760": {
        "nombre": "Ley Orgánica 1/2004, de Medidas de Protección Integral contra la Violencia de Género",
        "bloque_tema": [
            ("GACE", "bloque_03", "tema_09"), ("AUXILIAR", "bloque_01", "tema_16"), ("AGE", "bloque_03", "tema_07"),
        ],
    },
    "BOE-A-1954-15431": {
        "nombre": "Ley de Expropiación Forzosa, de 16 de diciembre de 1954",
        "bloque_tema": [
            ("GACE", "bloque_04", "tema_07"),
        ],
    },
    "BOE-A-2003-20254": {
        "nombre": "Ley 33/2003, del Patrimonio de las Administraciones Públicas",
        "bloque_tema": [
            ("GACE", "bloque_04", "tema_08"),
        ],
    },
    "BOE-A-1998-16718": {
        "nombre": "Ley 29/1998, reguladora de la Jurisdicción Contencioso-Administrativa",
        "bloque_tema": [
            ("GACE", "bloque_04", "tema_13"), ("AUXILIAR", "bloque_01", "tema_04"), ("AUXILIAR", "bloque_01", "tema_11"), ("AGE", "bloque_03", "tema_03"),
        ],
    },
    "BOE-A-2007-19814": {
        "nombre": "Ley 37/2007, sobre reutilización de la información del sector público",
        "bloque_tema": [
            ("AUXILIAR", "bloque_01", "tema_06"), ("AGE", "bloque_01", "tema_06"),
        ],
    },
    "BOE-A-1985-151": {
        "nombre": "Ley 53/1984, de Incompatibilidades del personal al servicio de las Administraciones Públicas",
        "bloque_tema": [
            ("AGE", "bloque_04", "tema_06"), ("GACE", "bloque_05", "tema_05"),
        ],
    },
    "BOE-A-2000-12140": {
        "nombre": "Real Decreto Legislativo 4/2000, texto refundido de la Ley sobre Seguridad Social de los Funcionarios Civiles del Estado (MUFACE)",
        "bloque_tema": [
            ("GACE", "bloque_06", "tema_08"), ("AUXILIAR", "bloque_01", "tema_14"), ("AGE", "bloque_04", "tema_07"), ("GACE", "bloque_05", "tema_09"),
        ],
    },
    "BOE-A-2012-5730": {
        "nombre": "Ley Orgánica 2/2012, de Estabilidad Presupuestaria y Sostenibilidad Financiera",
        "bloque_tema": [
            ("GACE", "bloque_06", "tema_01"), ("AGE", "bloque_05", "tema_01"),
        ],
    },
    "BOE-A-1982-11584": {
        "nombre": "Ley Orgánica 2/1982, del Tribunal de Cuentas",
        "bloque_tema": [
            ("GACE", "bloque_06", "tema_04"), ("AGE", "bloque_05", "tema_03"),
        ],
    },
    # Añadidas el 01/12/2026 tras los RD-ley 39/2026 (Estatuto de los
    # Trabajadores, Ley 3/2023 de Empleo, igualdad retributiva) y 41/2026
    # (Ley 1/2005, derechos de emisión), que ninguna entrada de arriba
    # cubría. "vigilar_desde": primera ejecución solo sobre lo cambiado
    # desde esa fecha (ver detectar_cambios_leyes_vigiladas), no sobre
    # todos los artículos de la ley. "auto_aplicar": a petición del dueño,
    # las propuestas del Estatuto de los Trabajadores y de la Ley 3/2023 se
    # aplican solas al temario (con la misma verificación de IA y la misma
    # comprobación de texto literal que una aprobación manual, y nunca si el
    # encabezado del artículo cambia: "requiere_revision"), se le avisa por
    # correo con el antes/después y se pueden revertir desde el panel; el
    # resto de leyes dejan la propuesta pendiente de aprobación manual.
    # La Ley 1/2005 (derechos de emisión) se quitó el 1-dic-2026: ese día
    # casó su art. 47 con el art. 47 (Red Natura 2000) de la Ley 42/2007 que
    # contiene el tema GACE 3, y el temario NO recoge el texto de la Ley
    # 1/2005. Su referencia no estaba en los códigos oficiales (BOE-443/435).
    # ERROR CORREGIDO el mismo día: la Ley 3/2023 de Empleo estaba con
    # BOE-A-2023-5366, que es la Ley 4/2023 (LGTBI); la Ley 3/2023 es
    # BOE-A-2023-5365. Ahora detectar_cambios_leyes_vigiladas compara el
    # título que da el BOE con el nombre de cada entrada y no vigila (y
    # avisa) si los números no coinciden.
    # El Estatuto de los Trabajadores (§ 60, inclusión parcial) y la Ley
    # 3/2023 (§ 24) figuran en el código oficial BOE-443 de GACE con esas
    # referencias BOE-A. El mapeo a temas es el de la numeración del
    # temario: si algún tema no existe o está vacío,
    # verificar_bloque_temas_referenciados lo avisa.
    "BOE-A-2015-11430": {
        "auto_aplicar": True,
        "repetir_primera_pasada": True,  # la del 1-dic-2026 no pudo leer los artículos (HTTP 400)
        "nombre": "Real Decreto Legislativo 2/2015, texto refundido de la Ley del Estatuto de los Trabajadores",
        "vigilar_desde": "2026-11-01",
        "bloque_tema": [
            ("GACE", "bloque_05", "tema_07"), ("GACE", "bloque_05", "tema_08"), ("AGE", "bloque_04", "tema_08"),
        ],
    },
    "BOE-A-2023-5365": {
        "auto_aplicar": True,
        "repetir_primera_pasada": True,  # la del 1-dic-2026 no pudo leer los artículos (HTTP 400)
        "nombre": "Ley 3/2023, de Empleo",
        "vigilar_desde": "2026-11-01",
        "bloque_tema": [
            ("GACE", "bloque_03", "tema_05"),
        ],
    },
    # Ampliación del 01/12/2026 con DATOS REALES del temario (copia diaria en
    # la rama temario-export), no con suposiciones: cada (oposición, bloque,
    # tema) de abajo es un tema cuyas fichas llevan de verdad el nombre de
    # esa norma (GACE y AUXILIAR titulan sus fichas con la norma; en AGE los
    # títulos son epígrafes y no se puede comprobar así, ahí se mantiene el
    # mapa anterior). Las referencias BOE-A salen del código electrónico
    # oficial (BOE-443 GACE, BOE-435 Auxiliar). Ninguna lleva "auto_aplicar":
    # sus cambios esperan la aprobación del dueño. "vigilar_desde": solo se
    # miran los cambios posteriores a esa fecha.
    "BOE-A-1980-18703": {
        "nombre": "Real Decreto 1674/1980, por el que se aprueba el Reglamento Orgánico del Consejo de Estado",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("GACE", "bloque_01", "tema_06"),
        ],
    },
    "BOE-A-1980-8648": {
        "nombre": "Ley Orgánica 3/1980, del Consejo de Estado",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("GACE", "bloque_01", "tema_06"),
        ],
    },
    "BOE-A-1986-1216": {
        "nombre": "Real Decreto 33/1986, por el que se aprueba el Reglamento de Régimen Disciplinario de los Funcionarios de la Administración del Estado",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("GACE", "bloque_05", "tema_02"), ("AUXILIAR", "bloque_01", "tema_14"), ("AGE", "bloque_04", "tema_06"),
        ],
    },
    "BOE-A-1989-14441": {
        "nombre": "Real Decreto 725/1989, sobre anticipos de Caja fija",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("GACE", "bloque_06", "tema_06"), ("AGE", "bloque_05", "tema_05"),
        ],
    },
    "BOE-A-1995-8729": {
        "nombre": "Real Decreto 364/1995, Reglamento General de Ingreso del Personal al servicio de la Administración General del Estado",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("GACE", "bloque_05", "tema_03"), ("GACE", "bloque_05", "tema_04"), ("AUXILIAR", "bloque_01", "tema_13"), ("AGE", "bloque_04", "tema_02"),
            ("AGE", "bloque_04", "tema_05"),
        ],
    },
    "BOE-A-1995-8730": {
        "nombre": "Real Decreto 365/1995, por el que se aprueba el Reglamento de Situaciones Administrativas de los Funcionarios Civiles de la Administración General…",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("GACE", "bloque_05", "tema_05"), ("AUXILIAR", "bloque_01", "tema_13"), ("AGE", "bloque_04", "tema_04"),
        ],
    },
    "BOE-A-1996-1578": {
        "nombre": "Real Decreto 2188/1995, por el que se desarrolla el régimen del control interno ejercido por la Intervención General de la Administración del Estado",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("GACE", "bloque_06", "tema_04"),
        ],
    },
    "BOE-A-1996-4997": {
        "nombre": "Real Decreto 208/1996, por el que se regulan los servicios de información administrativa y atención al ciudadano",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("GACE", "bloque_03", "tema_01"), ("AUXILIAR", "bloque_02", "tema_02"), ("AGE", "bloque_02", "tema_01"),
        ],
    },
    "BOE-A-2000-1007": {
        "nombre": "Real Decreto 2073/1999, por el que se modifica el Reglamento del Registro Central de Personal y las normas de coordinación con los de las restantes…",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("GACE", "bloque_05", "tema_03"), ("AUXILIAR", "bloque_01", "tema_13"), ("AGE", "bloque_04", "tema_01"),
        ],
    },
    "BOE-A-2002-10337": {
        "nombre": "Real Decreto 462/2002, sobre indemnizaciones por razón del servicio",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("GACE", "bloque_05", "tema_06"), ("AUXILIAR", "bloque_01", "tema_14"), ("AGE", "bloque_05", "tema_04"), ("GACE", "bloque_06", "tema_08"),
        ],
    },
    "BOE-A-2003-20977": {
        "nombre": "Ley 38/2003, General de Subvenciones",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("GACE", "bloque_06", "tema_04"), ("GACE", "bloque_06", "tema_05"), ("AGE", "bloque_03", "tema_05"), ("AGE", "bloque_05", "tema_06"),
            ("GACE", "bloque_04", "tema_06"),
        ],
    },
    "BOE-A-2003-21614": {
        "nombre": "Ley 47/2003, General Presupuestaria",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("AUXILIAR", "bloque_01", "tema_15"), ("GACE", "bloque_06", "tema_01"), ("GACE", "bloque_06", "tema_02"), ("GACE", "bloque_06", "tema_03"),
            ("GACE", "bloque_06", "tema_04"), ("GACE", "bloque_06", "tema_05"), ("GACE", "bloque_06", "tema_06"), ("GACE", "bloque_06", "tema_07"),
            ("AGE", "bloque_05", "tema_01"), ("AGE", "bloque_05", "tema_02"), ("AGE", "bloque_05", "tema_03"), ("AGE", "bloque_05", "tema_05"),
        ],
    },
    "BOE-A-2003-7527": {
        "nombre": "Real Decreto 375/2003, por el que se aprueba el Reglamento General del Mutualismo Administrativo",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("GACE", "bloque_05", "tema_09"), ("AGE", "bloque_04", "tema_07"),
        ],
    },
    "BOE-A-2004-21221": {
        "nombre": "Real Decreto 2271/2004, por el que se regula el acceso al empleo público y la provisión de puestos de trabajo de las personas con discapacidad",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("GACE", "bloque_05", "tema_10"),
        ],
    },
    "BOE-A-2005-14836": {
        "nombre": "Real Decreto 951/2005, por el que se establece el marco general para la mejora de la calidad en la Administración General del Estado",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("GACE", "bloque_03", "tema_01"), ("AUXILIAR", "bloque_02", "tema_02"), ("AGE", "bloque_02", "tema_01"),
        ],
    },
    "BOE-A-2006-13371": {
        "nombre": "Real Decreto 887/2006, por el que se aprueba el Reglamento de la Ley 38/2003, de 17 de noviembre, General de Subvenciones",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("GACE", "bloque_06", "tema_05"), ("AGE", "bloque_05", "tema_06"),
        ],
    },
    "BOE-A-2006-21990": {
        "nombre": "Ley 39/2006, de Promoción de la Autonomía Personal y Atención a las personas en situación de dependencia",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("AUXILIAR", "bloque_01", "tema_16"), ("AGE", "bloque_03", "tema_07"),
        ],
    },
    "BOE-A-2006-7899": {
        "nombre": "Ley Orgánica 2/2006, de Educación",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("GACE", "bloque_03", "tema_01"), ("GACE", "bloque_03", "tema_05"), ("GACE", "bloque_03", "tema_09"), ("GACE", "bloque_03", "tema_10"),
        ],
    },
    "BOE-A-2007-21490": {
        "nombre": "Ley 42/2007, del Patrimonio Natural y de la Biodiversidad",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("GACE", "bloque_03", "tema_03"),
        ],
    },
    "BOE-A-2009-17242": {
        "nombre": "Ley 12/2009, reguladora del derecho de asilo y de la protección subsidiaria",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("GACE", "bloque_03", "tema_06"),
        ],
    },
    "BOE-A-2010-1331": {
        "nombre": "Real Decreto 4/2010, por el que se regula el Esquema Nacional de Interoperabilidad en el ámbito de la Administración Electrónica",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("GACE", "bloque_04", "tema_12"),
        ],
    },
    "BOE-A-2010-6710": {
        "nombre": "Orden EHA/1037/2010, de 13 de abril, por la que se aprueba el Plan General de Contabilidad Pública",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("GACE", "bloque_06", "tema_04"), ("GACE", "bloque_06", "tema_05"), ("GACE", "bloque_06", "tema_06"), ("GACE", "bloque_06", "tema_07"),
        ],
    },
    "BOE-A-2013-12632": {
        "nombre": "Real Decreto Legislativo 1/2013, por el que se aprueba el Texto Refundido de la Ley General de derechos de las personas con discapacidad y de su…",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("GACE", "bloque_05", "tema_10"), ("AUXILIAR", "bloque_01", "tema_16"), ("AUXILIAR", "bloque_02", "tema_01"), ("AGE", "bloque_02", "tema_01"),
            ("AGE", "bloque_03", "tema_07"),
        ],
    },
    "BOE-A-2013-12888": {
        "nombre": "Ley 20/2013, de garantía de la unidad de mercado",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("GACE", "bloque_03", "tema_02"),
        ],
    },
    "BOE-A-2014-10908": {
        "nombre": "Orden HAP/1949/2014, de 13 de octubre, por la que se regula el Punto de Acceso General de la Administración General del Estado y se crea su sede…",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("GACE", "bloque_04", "tema_12"), ("AUXILIAR", "bloque_02", "tema_04"), ("AGE", "bloque_02", "tema_03"),
        ],
    },
    "BOE-A-2014-3248": {
        "nombre": "Ley 2/2014, de la Acción y del Servicio Exterior del Estado",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("AUXILIAR", "bloque_01", "tema_08"), ("GACE", "bloque_01", "tema_08"), ("AGE", "bloque_01", "tema_08"),
        ],
    },
    "BOE-A-2015-11724": {
        "nombre": "Real Decreto Legislativo 8/2015, por el que se aprueba el texto refundido de la Ley General de la Seguridad Social",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("GACE", "bloque_03", "tema_04"), ("GACE", "bloque_06", "tema_02"), ("GACE", "bloque_06", "tema_05"), ("GACE", "bloque_06", "tema_07"),
            ("GACE", "bloque_06", "tema_08"), ("AGE", "bloque_04", "tema_09"),
        ],
    },
    "BOE-A-2015-9228": {
        "nombre": "Orden HAP/1724/2015, de 31 de julio, por la que se regula la elaboración de la Cuenta General del Estado",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("GACE", "bloque_06", "tema_04"),
        ],
    },
    "BOE-A-2017-8652": {
        "nombre": "Orden HFP/688/2017, de 20 de julio, por la que se establecen las bases comunes que regirán los procesos selectivos para el ingreso o el acceso en…",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("GACE", "bloque_05", "tema_03"),
        ],
    },
    "BOE-A-2020-10270": {
        "nombre": "Orden DSA/819/2020, de 3 de septiembre, por la que se regula la composición y funcionamiento del Consejo de Desarrollo Sostenible",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("AUXILIAR", "bloque_01", "tema_06"), ("AGE", "bloque_01", "tema_06"),
        ],
    },
    "BOE-A-2021-21651": {
        "nombre": "Ley 20/2021, de medidas urgentes para la reducción de la temporalidad en el empleo público",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("GACE", "bloque_05", "tema_03"),
        ],
    },
    "BOE-A-2021-21788": {
        "nombre": "Real Decreto-ley 32/2021, de medidas urgentes para la reforma laboral, la garantía de la estabilidad en el empleo y la transformación del mercado de…",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("GACE", "bloque_05", "tema_07"), ("GACE", "bloque_05", "tema_08"),
        ],
    },
    "BOE-A-2021-5032": {
        "nombre": "Real Decreto 203/2021, por el que se aprueba el Reglamento de actuación y funcionamiento del sector público por medios electrónicos",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("GACE", "bloque_04", "tema_12"), ("AUXILIAR", "bloque_02", "tema_04"), ("AGE", "bloque_02", "tema_03"),
        ],
    },
    "BOE-A-2022-10757": {
        "nombre": "Ley 11/2022, General de Telecomunicaciones",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("GACE", "bloque_03", "tema_10"),
        ],
    },
    "BOE-A-2022-11589": {
        "nombre": "Ley 15/2022, integral para la igualdad de trato y la no discriminación",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("AUXILIAR", "bloque_01", "tema_16"), ("GACE", "bloque_03", "tema_09"), ("AGE", "bloque_03", "tema_07"),
        ],
    },
    "BOE-A-2017-13065": {
        "nombre": "Real Decreto 931/2017, por el que se regula la Memoria del Análisis de Impacto Normativo",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("GACE", "bloque_03", "tema_01"),
        ],
    },
    "BOE-A-1985-12534": {
        "nombre": "Ley 16/1985, del Patrimonio Histórico Español",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("AUXILIAR", "bloque_02", "tema_03"), ("AGE", "bloque_02", "tema_02"),
        ],
    },
    "BOE-A-2011-18541": {
        "nombre": "Real Decreto 1708/2011, por el que se establece el Sistema Español de Archivos",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("AUXILIAR", "bloque_02", "tema_03"), ("AGE", "bloque_02", "tema_02"),
        ],
    },
    "BOE-A-2007-6239": {
        "nombre": "Real Decreto 366/2007, condiciones de accesibilidad y no discriminación de las personas con discapacidad en sus relaciones con la AGE",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("AUXILIAR", "bloque_02", "tema_01"), ("AGE", "bloque_02", "tema_01"),
        ],
    },
    "BOE-A-2001-21090": {
        "nombre": "Ley Orgánica 4/2001, reguladora del Derecho de Petición",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("AUXILIAR", "bloque_02", "tema_02"), ("AGE", "bloque_02", "tema_01"),
        ],
    },
    "BOE-A-2009-18731": {
        "nombre": "Ley 17/2009, sobre el libre acceso a las actividades de servicios y su ejercicio",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("AUXILIAR", "bloque_02", "tema_04"), ("AGE", "bloque_02", "tema_03"),
        ],
    },
    "BOE-A-1978-31229": {
        "nombre": "Constitución Española",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("AUXILIAR", "bloque_01", "tema_01"), ("AUXILIAR", "bloque_01", "tema_02"), ("AUXILIAR", "bloque_01", "tema_03"), ("AUXILIAR", "bloque_01", "tema_04"),
            ("AUXILIAR", "bloque_01", "tema_05"), ("AUXILIAR", "bloque_01", "tema_09"), ("AUXILIAR", "bloque_01", "tema_15"), ("AGE", "bloque_01", "tema_01"),
            ("AGE", "bloque_01", "tema_02"), ("AGE", "bloque_01", "tema_03"), ("AGE", "bloque_01", "tema_04"), ("AGE", "bloque_01", "tema_05"),
            ("AGE", "bloque_01", "tema_09"), ("AGE", "bloque_01", "tema_10"), ("AGE", "bloque_01", "tema_11"), ("AGE", "bloque_03", "tema_01"),
            ("AGE", "bloque_03", "tema_05"), ("AGE", "bloque_03", "tema_06"), ("AGE", "bloque_04", "tema_02"), ("AGE", "bloque_05", "tema_01"),
            ("GACE", "bloque_01", "tema_01"), ("GACE", "bloque_01", "tema_04"), ("GACE", "bloque_01", "tema_05"), ("GACE", "bloque_04", "tema_01"),
            ("GACE", "bloque_04", "tema_02"), ("GACE", "bloque_04", "tema_06"), ("GACE", "bloque_04", "tema_11"), ("GACE", "bloque_06", "tema_01"),
            ("GACE", "bloque_06", "tema_02"),
        ],
    },
    "BOE-A-2022-21677": {
        "nombre": "Ley 27/2022, de institucionalización de la evaluación de políticas públicas en la Administración General del Estado",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("GACE", "bloque_03", "tema_01"), ("GACE", "bloque_03", "tema_07"),
        ],
    },
    "BOE-A-2022-3409": {
        "nombre": "Orden HFP/147/2022, de 2 de marzo, sobre documentación y tramitación de expedientes de modificaciones presupuestarias y de autorizaciones para…",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("GACE", "bloque_06", "tema_03"),
        ],
    },
    "BOE-A-2023-25758": {
        "nombre": "Real Decreto-ley 6/2023, medidas urgentes para la ejecución del Plan de Recuperación, Transformación y Resiliencia (justicia, función pública, régimen local y mecenazgo)",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("GACE", "bloque_05", "tema_03"), ("GACE", "bloque_05", "tema_04"),
        ],
    },
    "BOE-A-2023-5366": {
        "nombre": "Ley 4/2023, para la igualdad real y efectiva de las personas trans y para la garantía de los derechos de las personas LGTBI",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("AUXILIAR", "bloque_01", "tema_16"), ("GACE", "bloque_03", "tema_09"), ("AGE", "bloque_03", "tema_07"),
        ],
    },
    "BOE-A-2024-15944": {
        "nombre": "Real Decreto 615/2024, por el que se aprueba el Estatuto del Consejo de Transparencia y Buen Gobierno, A.A.I",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("GACE", "bloque_03", "tema_07"),
        ],
    },
    "BOE-A-2024-20402": {
        "nombre": "Real Decreto 1026/2024, por el que se desarrolla el conjunto planificado de las medidas para la igualdad y no discriminación de las personas LGTBI en…",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("AUXILIAR", "bloque_01", "tema_16"), ("GACE", "bloque_03", "tema_09"),
        ],
    },
    "BOE-A-2024-22438": {
        "nombre": "Ley 3/2024, para mejorar la calidad de vida de personas con Esclerosis Lateral Amiotrófica y otras enfermedades o procesos de alta complejidad y…",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("GACE", "bloque_05", "tema_10"),
        ],
    },
    "BOE-A-2025-15426": {
        "nombre": "Orden PJC/804/2025, de 23 de julio, por la que se establecen criterios generales para la adaptación de medios y tiempos y la realización de otros…",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("GACE", "bloque_05", "tema_10"),
        ],
    },
    "BOE-A-2025-24545": {
        "nombre": "Ley 9/2025, de Movilidad Sostenible",
        "vigilar_desde": "2026-12-01",
        "bloque_tema": [
            ("GACE", "bloque_03", "tema_01"), ("GACE", "bloque_03", "tema_03"),
        ],
    },
}


def _ampliar_leyes_vigiladas_con_justicia(leyes):
    """Añade a LEYES_VIGILADAS las normas del temario de los tres cuerpos de Justicia (públicos desde el 14-12-2026).

    Se derivan de las propias especificaciones del temario (especificaciones_temario/justicia_*.py): cada norma
    del BOE que alimenta un tema vigila ese tema. Así la lista no puede quedarse desfasada respecto al temario
    cargado. Las normas que ya vigilaba otra oposición (Constitución, LOPJ, TREBEP...) solo ganan los temas de
    Justicia; las nuevas empiezan a vigilarse desde la fecha de salida a producción."""
    try:
        from especificaciones_temario import justicia_auxilio, justicia_gestion, justicia_tramitacion
    except Exception:  # pragma: no cover - un fallo aquí no debe tumbar la vigilancia de las demás oposiciones
        logger.exception("No se pudieron cargar las especificaciones de Justicia para la vigilancia del BOE")
        return leyes
    for oposicion, modulo in (("GESTION_PROCESAL", justicia_gestion), ("TRAMITACION_PROCESAL", justicia_tramitacion),
                              ("AUXILIO_JUDICIAL", justicia_auxilio)):
        for clave, tema in modulo.TEMAS.items():
            bloque_id, tema_id = clave.split("/")
            for fuente in tema.get("fuentes", []):
                boe_id = fuente.get("boe_id")
                if not boe_id:
                    continue
                config = leyes.setdefault(boe_id, {"nombre": fuente.get("norma") or boe_id, "vigilar_desde": "2026-12-14", "bloque_tema": []})
                entrada = (oposicion, bloque_id, tema_id)
                if entrada not in config["bloque_tema"]:
                    config["bloque_tema"].append(entrada)
    return leyes


_ampliar_leyes_vigiladas_con_justicia(LEYES_VIGILADAS)

# Nombres oficiales de los 3 cuerpos (ya usados en oposiciones.py), para
# filtrar el sumario diario del BOE y quedarnos solo con lo relevante para
# esta web.
PALABRAS_CLAVE_OPOSICION = {
    "AGE": "Cuerpo General Administrativo del Estado",
    "GACE": "Cuerpo de Gestión de la Administración Civil del Estado",
    "AUXILIAR": "Cuerpo General Auxiliar de la Administración del Estado",
    # Cuerpos Generales de la Administración de Justicia (públicos desde el 14-12-2026). Los títulos del BOE suelen
    # agruparlos («a los Cuerpos de Gestión Procesal y Administrativa, Tramitación Procesal y Administrativa y
    # Auxilio Judicial»), así que se busca el nombre sin el «Cuerpo de» delante.
    "GESTION_PROCESAL": "Gestión Procesal y Administrativa",
    "TRAMITACION_PROCESAL": "Tramitación Procesal y Administrativa",
    "AUXILIO_JUDICIAL": "Auxilio Judicial",
}

# Palabras que, junto al nombre de un cuerpo, indican que una entrada del
# sumario es un aviso relevante (convocatoria, lista, fecha de examen...) y
# no una mención de paso del cuerpo en otro contexto.
_PALABRAS_TIPO_AVISO = (
    "convocatoria", "lista de admitidos", "lista provisional", "lista definitiva",
    "admitidos y excluidos", "tribunal calificador", "fecha del ejercicio",
    "fecha de examen", "relación de aprobados", "listas de aprobados",
    "llamamiento extraordinario", "relación de personas aprobadas",
    "se convoca",  # Justicia: «por la que se convocan procesos selectivos» (no dice «convocatoria»)
)

_TIPO_POR_PALABRA_CLAVE = {
    "convocatoria": "convocatoria",
    "lista de admitidos": "lista_admitidos",
    "lista provisional": "lista_admitidos",
    "lista definitiva": "lista_admitidos",
    "admitidos y excluidos": "lista_admitidos",
    "tribunal calificador": "tribunal",
    "fecha del ejercicio": "fecha_examen",
    "fecha de examen": "fecha_examen",
    "relación de aprobados": "aprobados",
    "listas de aprobados": "aprobados",
    "se convoca": "convocatoria",
    "relación de personas aprobadas": "aprobados",  # Justicia: «por la que se publica la relación de personas aprobadas»
    # Visto en la práctica en una resolución de la Comisión Permanente de
    # Selección (llamamiento a un grupo reducido de aspirantes a un
    # examen de repesca) -- esa concreta se publica solo en el portal de
    # firma/validación del INAP (run.gob.es), no en el BOE, así que esta
    # palabra clave solo ayuda si algún día un caso similar sí llega a
    # publicarse en el sumario del BOE. Tipo propio (no "fecha_examen"):
    # ese se reserva para la fecha del ejercicio de la convocatoria
    # oficial, un llamamiento extraordinario es otra cosa (repesca).
    "llamamiento extraordinario": "llamamiento_extraordinario",
}

# Términos genéricos (sin nombrar ningún cuerpo) que pueden indicar que una
# disposición del BOE afecta igualmente al temario o a las convocatorias --
# visto en producción: el Real Decreto 606/2026, de 22 de julio (Estatuto de
# la Autoridad Independiente para la Igualdad de Trato y la No
# Discriminación) modificó el temario de Turno Libre de GACE/AGE/AUXILIAR
# sin mencionar ningún cuerpo en su título, así que PALABRAS_CLAVE_OPOSICION
# nunca lo habría detectado. Estas palabras NO clasifican nada por sí solas
# -- son deliberadamente genéricas y, usadas solas, darían decenas de falsos
# positivos al día (cualquier nombramiento o subvención menciona "sector
# público") -- solo sirven para preseleccionar del sumario del día un
# puñado de titulares candidatos que luego sí se le pasan a la IA (ver
# _clasificar_relevancia_temario_con_ia) para que decida con criterio real.
_PALABRAS_POSIBLE_RELEVANCIA_TEMARIO = (
    "empleado público", "empleados públicos", "función pública", "empleo público",
    "administración general del estado", "administración pública", "administraciones públicas",
    "sector público", "estatuto básico", "autoridad independiente", "organismo autónomo",
    "personal al servicio",
    # Añadidas tras los RD-ley 39 y 41/2026 (nov. 2026): reforman el Estatuto
    # de los Trabajadores / la Ley 3/2023 de Empleo / la Ley 1/2005 de
    # derechos de emisión, que están en el temario de GACE y AGE (personal
    # laboral, políticas de empleo, política ambiental) sin nombrar ningún
    # cuerpo en su título.
    "estatuto de los trabajadores", "igualdad retributiva", "derechos de emisión",
)

# Cuántos días hacia atrás se revisa como máximo si el ciclo diario se ha
# saltado alguno (cron caído, primer despliegue del workflow...) -- sin
# esto, detectar_avisos_oficiales solo miraba el sumario de "hoy" y
# cualquier publicación de un día sin ejecución se perdía para siempre, sin
# ninguna forma de recuperarla (así se perdió el RD 606/2026, publicado un
# día antes de que este workflow se activara por primera vez). Acotado (no
# "desde el principio de los tiempos") para no lanzar un backfill sin
# límite si el estado se resetea alguna vez o esto no se ha ejecutado nunca.
_DIAS_MAX_BACKFILL = 5

# Tope de títulos candidatos que se le pasan a _clasificar_relevancia_temario_con_ia
# en una sola ejecución -- control de coste: un día atípico con muchos
# títulos que rozan los términos genéricos de _PALABRAS_POSIBLE_RELEVANCIA_TEMARIO
# (o varios días de backfill acumulados) no debe traducirse en un prompt
# sin límite ni en una llamada desproporcionadamente cara.
_MAX_CANDIDATOS_RELEVANCIA_IA_POR_CICLO = 30

# detectar_avisos_inap: el BOE nunca sirve para esto (vigila su propio
# sumario, nunca la web del INAP) -- publicaciones como listas de
# admitidos/notas de corte de la Comisión Permanente de Selección se
# publican solo en inap.es/run.gob.es, nunca en el BOE. Con la API de
# Search de DeepSeek (0,75$/1000 solicitudes con éxito, ver
# deepseek_utils.buscar_web_deepseek) una consulta fija por cuerpo, una vez
# al día, cuesta céntimos al año -- deliberadamente NO una por usuario ni
# una lista abierta de variantes, para que el coste se mantenga acotado y
# previsible sin tener que montar ninguna infraestructura de facturación
# por solicitud para un volumen tan pequeño.
_CONSULTAS_VIGILANCIA_INAP = (
    "INAP Comisión Permanente de Selección Cuerpo General Administrativo AGE lista admitidos nota de corte",
    "INAP Comisión Permanente de Selección Cuerpo de Gestión GACE lista admitidos nota de corte",
    "INAP Comisión Permanente de Selección Cuerpo General Auxiliar Administrativo lista admitidos nota de corte",
)


def _prompt_relevancia_inap(resultados, existentes=None):
    listado = "\n".join(
        f"{i}: TÍTULO: {r['titulo']}\n   RESUMEN: {r['snippet'][:300]}\n   URL: {r['url']}"
        for i, r in enumerate(resultados)
    )
    ya_listados = "\n".join(
        f"- {e.get('fecha_boe') or '-'} · {e.get('tipo') or '-'} · {','.join(e.get('oposiciones') or [])} · {e.get('titulo') or ''}"
        for e in (existentes or [])
    ) or "(ninguno)"
    system = (
        "Eres un analista que vigila publicaciones de la Comisión Permanente de Selección / INAP para "
        "una web de preparación de oposiciones a 3 cuerpos de la Administración General del Estado por "
        "turno libre: AGE (Cuerpo General Administrativo), GACE (Cuerpo de Gestión de la Administración "
        "Civil del Estado) y AUXILIAR (Cuerpo General Auxiliar). Te llegan resultados de una búsqueda web "
        "(título, resumen y URL) que pueden o no ser una publicación REAL y oficial de un proceso "
        "selectivo de estos 3 cuerpos (lista de admitidos/excluidos, nota de corte, convocatoria, fecha "
        "de examen, relación de aprobados...).\n\n"
        "Para cada resultado, decide si es RAZONABLE PENSAR que es de verdad una publicación oficial "
        "nueva de ese tipo para uno de estos 3 cuerpos -- no un blog, foro, academia privada, noticia de "
        "prensa hablando del tema de pasada, o una publicación de una convocatoria distinta/otro cuerpo. "
        "Sé conservador: ante la duda, no lo marques como relevante. Indica también a qué cuerpo(s) -- de "
        "AGE, GACE, AUXILIAR -- afecta, y qué tipo de publicación es (una de: \"convocatoria\", "
        "\"lista_admitidos\", \"aprobados\", \"fecha_examen\", \"tribunal\", \"llamamiento_extraordinario\"; "
        "si no estás seguro del tipo exacto pero sí de que es relevante, usa \"lista_admitidos\").\n\n"
        "AVISOS YA REGISTRADOS (publicados, pendientes o descartados) -- NO repitas lo que ya está:\n"
        f"{ya_listados}\n"
        "Si un resultado es el MISMO documento o la MISMA fase de un proceso ya registrado (aunque venga de "
        "otro portal o con otra URL: administracion.gob.es suele volver a listar lo que ya publicó el INAP), "
        "devuelve relevante=false y duplicado=true. Si es una fase distinta (p. ej. la relación DEFINITIVA "
        "de aprobados tras la provisional) o una convocatoria nueva, sí es relevante.\n\n"
        "\"motivo\" es una frase breve que leerá el dueño de la web para decidir si publica: di QUÉ se publica y para qué cuerpo, "
        "sin hablar de los avisos ya registrados ni de tu propio análisis. Además: \"fecha_publicacion\" (AAAAMMDD) SOLO si el título o el resumen la dicen explícitamente; "
        "si no, null -- nunca la deduzcas ni uses la de hoy. \"titulo_descriptivo\": si el título original es "
        "pobre o genérico (p. ej. \"Detalle de convocatoria\"), un título claro de una línea que diga qué "
        "se publica y para qué cuerpo, basado SOLO en el resumen; si ya es descriptivo, null.\n\n"
        "Devuelve ÚNICAMENTE un JSON con esta forma exacta, con una entrada por cada resultado recibido "
        "(mismo índice que en el enunciado), sin texto adicional:\n"
        '{"resultados": [{"indice": 0, "relevante": true, "duplicado": false, "oposiciones": ["AGE"], '
        '"tipo": "lista_admitidos", "fecha_publicacion": null, "titulo_descriptivo": null, '
        '"motivo": "una frase breve"}]}'
    )
    user = f"RESULTADOS:\n{listado}"
    return system, user


_PATRON_FECHA_AAAAMMDD = re.compile(r"^\d{8}$")


def _clasificar_relevancia_inap_con_ia(resultados, existentes=None, descartes=None):
    """Misma filosofía que _clasificar_relevancia_temario_con_ia: una sola
    llamada a DeepSeek para TODOS los resultados del ciclo (nunca una por
    resultado). Devuelve {indice: {"oposiciones", "tipo", "motivo",
    "fecha_publicacion" (o None), "titulo_descriptivo" (o None)}} solo para
    los índices relevantes; `descartes` (lista opcional) recibe los índices
    que la IA marcó como duplicado. Ante cualquier fallo devuelve {} -- un
    ciclo sin esta clasificación no es peor que no tener detectar_avisos_inap."""
    if not resultados:
        return {}
    system, user = _prompt_relevancia_inap(resultados, existentes)
    raw = call_deepseek_api(
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        temperature=0.0,
        max_tokens=min(4000, 300 + 200 * len(resultados)),
        response_format_json=True,
    )
    if not raw:
        return {}
    try:
        datos = json.loads(raw)
    except json.JSONDecodeError:
        return {}
    if not isinstance(datos, dict):
        return {}
    oposiciones_validas = set(PALABRAS_CLAVE_OPOSICION.keys())
    tipos_validos = set(_TIPO_POR_PALABRA_CLAVE.values()) | {"aprobados"}
    salida = {}
    for entrada in (datos.get("resultados") or []):
        if not isinstance(entrada, dict):
            continue
        try:
            indice = int(entrada.get("indice"))
        except (TypeError, ValueError):
            continue
        if entrada.get("duplicado") is True:
            if descartes is not None:
                descartes.append(indice)
            continue
        if entrada.get("relevante") is not True:
            continue
        oposiciones = [o for o in (entrada.get("oposiciones") or []) if o in oposiciones_validas]
        tipo = entrada.get("tipo") if entrada.get("tipo") in tipos_validos else "lista_admitidos"
        fecha = str(entrada.get("fecha_publicacion") or "").strip().replace("-", "")
        titulo_desc = str(entrada.get("titulo_descriptivo") or "").strip()
        salida[indice] = {
            "oposiciones": oposiciones or list(oposiciones_validas),
            "tipo": tipo,
            "motivo": str(entrada.get("motivo") or "").strip()[:300],
            "fecha_publicacion": fecha if _PATRON_FECHA_AAAAMMDD.match(fecha) and _fecha_no_futura(fecha) else None,
            "titulo_descriptivo": titulo_desc[:200] or None,
        }
    return salida


def _fecha_no_futura(fecha_aaaammdd):
    try:
        return datetime.strptime(fecha_aaaammdd, "%Y%m%d").date() <= datetime.utcnow().date()
    except ValueError:
        return False


# Títulos que no dicen NADA de qué se publica (portales que titulan cada ficha
# igual): sin su resumen, el panel no puede juzgarlos.
_TITULOS_GENERICOS = {
    "detalle de convocatoria", "detalle de empleo", "detalle", "detalle del empleo", "resultados empleo",
    "resultados de empleo", "convocatoria", "convocatorias", "empleo publico", "inicio", "resultados",
    "ficha de convocatoria", "ficha", "busqueda de convocatorias",
}
_SUFIJOS_PORTAL = re.compile(r"\s*[-|–—·]\s*(administracion\.gob\.es|inap\.es|inap|punto de acceso general|administraci[oó]n\.gob\.es)\s*$", re.IGNORECASE)


# Dominios de sedes oficiales: un aviso cuyo enlace no es de uno de ellos (portales de noticias, academias…) se marca para
# comprobarlo en la sede del INAP antes de publicarlo (visto el 21-12-2026 con un portal de noticias sobre GACE).
_DOMINIOS_OFICIALES = ("inap.gob.es", "inap.es", "administracion.gob.es", "boe.es", "run.gob.es", "mjusticia.gob.es", "hacienda.gob.es",
                       "politicaterritorial.gob.es", "mpr.gob.es", "mpt.gob.es", "sede.mpr.gob.es", "gob.es")


def _dominio_oficial(url):
    host = (urlparse(url).hostname or "").lower()
    return any(host == d or host.endswith("." + d) for d in _DOMINIOS_OFICIALES)


def _titulo_generico(titulo):
    """True si el título es genérico («Detalle de convocatoria») o demasiado
    corto para saber qué se publica."""
    t = _normalizar_para_comparar(_SUFIJOS_PORTAL.sub("", titulo or ""))
    if not t:
        return True
    return t in _TITULOS_GENERICOS or len(t.split()) < 3


def _avisos_registrados_para_comparar(db, limite=30):
    """Avisos ya registrados (cualquier estado) más recientes: para que la IA
    no repita lo ya publicado/descartado y para el descarte por URL."""
    avisos = [doc.to_dict() or {} for doc in db.collection("avisos_oficiales").stream()]
    avisos.sort(key=lambda a: a.get("fecha_deteccion", ""), reverse=True)
    return avisos[:limite]


def _normalizar_url(url):
    """Quita querystring/fragmento para deduplicar -- la misma publicación
    puede salir en la búsqueda con parámetros de tracking distintos cada
    vez (p. ej. ?utm_source=...)."""
    return (url or "").split("?")[0].split("#")[0].rstrip("/")


def _titulo_o_respaldo(titulo, url):
    """buscar_web_deepseek ya limpia cualquier etiqueta HTML del título,
    pero si eso deja el título vacío (una página cuyo "title" real era
    puro marcado, sin texto) mejor un título genérico pero legible que uno
    en blanco en /admin -- se usa el dominio de la URL."""
    if titulo:
        return titulo
    dominio = urlparse(url).netloc.removeprefix("www.")
    return f"Resultado de búsqueda en {dominio}" if dominio else "Resultado de búsqueda (sin título)"


def detectar_avisos_inap(db):
    """Complementa a detectar_avisos_oficiales (que SOLO vigila el sumario
    del BOE) con una búsqueda web real de publicaciones de la Comisión
    Permanente de Selección / INAP -- listas de admitidos, notas de corte,
    convocatorias -- que nunca pasan por el BOE. Una consulta fija por
    cuerpo (ver _CONSULTAS_VIGILANCIA_INAP), una vez al día (mismo cron que
    detectar_avisos_oficiales, ver blueprints/tareas_programadas.py), nunca
    por usuario. Deduplicado por URL (normalizada) en el mismo documento de
    estado que ya usa detectar_avisos_oficiales -- igual que ese, NUNCA
    publica nada solo: todo queda "pendiente" de aprobación manual desde
    /admin."""
    ref_estado = _doc_estado(db)
    estado = ref_estado.get().to_dict() or {}
    urls_ya_vistas = set(estado.get("avisos_inap_urls_vistas") or [])

    hoy = datetime.utcnow().strftime("%Y%m%d")
    candidatos = []  # [{"titulo", "url", "snippet"}]
    urls_nuevas_este_ciclo = set()
    consultas_realizadas = 0
    genericos_descartados = 0
    # Avisos ya registrados (publicados, pendientes o descartados): se usan
    # para descartar por URL y para que la IA no repita lo que ya está.
    registrados = _avisos_registrados_para_comparar(db)
    urls_registradas = {
        _normalizar_url(a.get(campo)) for a in registrados for campo in ("url_inap", "url_boe") if a.get(campo)
    }

    for consulta in _CONSULTAS_VIGILANCIA_INAP:
        consultas_realizadas += 1
        resultados = buscar_web_deepseek(consulta, count=5)
        if resultados is None:
            logger.warning("Vigilancia INAP: fallo en la búsqueda web para %r, se continúa con las demás", consulta)
            continue
        for resultado in resultados:
            url_norm = _normalizar_url(resultado["url"])
            if not url_norm or url_norm in urls_ya_vistas or url_norm in urls_nuevas_este_ciclo:
                continue
            urls_nuevas_este_ciclo.add(url_norm)
            if url_norm in urls_registradas:
                continue  # ya hay un aviso con esta misma página
            if _titulo_generico(resultado["titulo"]) and len((resultado.get("snippet") or "").split()) < 8:
                # «Detalle de convocatoria» sin nada más: no se puede juzgar
                # qué es. Se anota como vista para no reevaluarla cada día.
                genericos_descartados += 1
                continue
            candidatos.append(resultado)

    creados = 0
    duplicados = []
    if candidatos:
        resultados_ia = _clasificar_relevancia_inap_con_ia(candidatos, existentes=registrados, descartes=duplicados)
        for indice, candidato in enumerate(candidatos):
            resultado = resultados_ia.get(indice)
            if not resultado:
                continue
            titulo = candidato["titulo"]
            if _titulo_generico(titulo):
                # El título original no dice nada: se usa el descriptivo que
                # propone la IA a partir del resumen; sin él, no se crea.
                if not resultado.get("titulo_descriptivo"):
                    genericos_descartados += 1
                    continue
                titulo = resultado["titulo_descriptivo"]
            fecha_real = resultado.get("fecha_publicacion")
            motivo = resultado["motivo"]
            if not _dominio_oficial(candidato["url"]):
                motivo = f"⚠ Fuente NO oficial ({urlparse(candidato['url']).netloc.removeprefix('www.')}): comprobar en la sede del INAP antes de publicar. {motivo}"[:300]
            _guardar_aviso_oficial(
                db, _titulo_o_respaldo(titulo, candidato["url"]), resultado["oposiciones"], resultado["tipo"],
                fecha_real or hoy, url=candidato["url"], campo_url="url_inap", motivo_ia=motivo,
                fecha_confirmada=bool(fecha_real),
            )
            creados += 1

    if urls_nuevas_este_ciclo:
        urls_ya_vistas = urls_ya_vistas | urls_nuevas_este_ciclo
        ref_estado.set({"avisos_inap_urls_vistas": list(urls_ya_vistas)[-500:]}, merge=True)

    logger.info(
        "Vigilancia INAP: %s consultas, %s candidatos nuevos, %s avisos creados, %s genéricos descartados, %s duplicados descartados %s",
        consultas_realizadas, len(candidatos), creados, genericos_descartados, len(duplicados),
        [candidatos[i]["url"] for i in duplicados if 0 <= i < len(candidatos)],
    )
    return creados


def _fechas_a_revisar(estado):
    """Normalmente devuelve solo [hoy]; si quedan días sin revisar desde la
    última ejecución (ver _DIAS_MAX_BACKFILL de arriba), los añade también,
    en orden cronológico. Siempre incluye HOY, aunque el estado diga que ya
    se revisó (p. ej. una segunda ejecución manual el mismo día) -- así
    "desde" nunca queda por delante de "hoy" y la lista jamás sale vacía;
    volver a mirar el sumario de hoy es idempotente gracias al deduplicado
    por avisos_ids_vistos."""
    hoy = datetime.utcnow().date()
    minimo = hoy - timedelta(days=_DIAS_MAX_BACKFILL - 1)
    desde = minimo
    ultima_str = estado.get("avisos_ultima_fecha_revisada")
    if ultima_str:
        try:
            desde = max(minimo, datetime.strptime(ultima_str, "%Y%m%d").date() + timedelta(days=1))
        except ValueError:
            pass
    desde = min(desde, hoy)
    fechas = []
    fecha = desde
    while fecha <= hoy:
        fechas.append(fecha.strftime("%Y%m%d"))
        fecha += timedelta(days=1)
    return fechas


def _prompt_relevancia_temario(titulos):
    listado = "\n".join(f"{i}: {t}" for i, t in enumerate(titulos))
    system = (
        "Eres un analista que vigila el BOE para una web de preparación de oposiciones a 3 cuerpos de "
        "la Administración General del Estado por turno libre: AGE (Cuerpo General Administrativo), "
        "GACE (Cuerpo de Gestión de la Administración Civil del Estado) y AUXILIAR (Cuerpo General "
        "Auxiliar). Te llega una lista de títulos de disposiciones publicadas en el BOE que mencionan "
        "de forma genérica la Administración o el empleo público, pero SIN nombrar literalmente ninguno "
        "de esos 3 cuerpos -- por eso no las ha detectado ya el filtro automático de palabras clave, y "
        "hace falta tu criterio.\n\n"
        "Para cada título, decide si es RAZONABLE PENSAR que puede afectar al TEMARIO o a las "
        "CONVOCATORIAS de esos 3 cuerpos -- por ejemplo, crea o reforma un organismo, ley o estatuto "
        "que se estudia en un temario de oposición a la Administración General del Estado, o afecta de "
        "forma directa a un proceso selectivo, aunque sea indirectamente. Sé conservador: NO marques "
        "como relevante una disposición que solo menciona la Administración Pública de pasada "
        "(nombramientos concretos, subvenciones puntuales, convenios de colaboración...) sin relación "
        "real con el contenido de un temario de oposición. Indica también a qué cuerpo(s) -- de AGE, "
        "GACE, AUXILIAR -- afecta probablemente; si no puedes distinguirlo, incluye los 3.\n\n"
        "Devuelve ÚNICAMENTE un JSON con esta forma exacta, con una entrada por cada título recibido "
        "(mismo índice que en el enunciado), sin texto adicional:\n"
        '{"resultados": [{"indice": 0, "relevante": true, "oposiciones": ["AGE"], "motivo": "una frase breve"}]}'
    )
    user = f"TÍTULOS:\n{listado}"
    return system, user


def _clasificar_relevancia_temario_con_ia(titulos):
    """Una sola llamada a DeepSeek para TODOS los títulos candidatos del
    ciclo (nunca una por título, para no multiplicar llamadas). Devuelve
    {indice: {"oposiciones": [...],
    "motivo": "..."}} solo para los índices que la IA considera relevantes;
    ante cualquier fallo (sin respuesta, JSON inválido) devuelve {} -- un
    ciclo sin esta clasificación extra no es peor que el comportamiento
    anterior a esta función, así que nunca merece romper el resto de
    detectar_avisos_oficiales."""
    if not titulos:
        return {}
    system, user = _prompt_relevancia_temario(titulos)
    raw = call_deepseek_api(
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        temperature=0.0,
        max_tokens=min(4000, 200 + 150 * len(titulos)),
        response_format_json=True,
    )
    if not raw:
        return {}
    try:
        datos = json.loads(raw)
    except json.JSONDecodeError:
        return {}
    if not isinstance(datos, dict):
        return {}
    oposiciones_validas = set(PALABRAS_CLAVE_OPOSICION.keys())
    resultados = {}
    for entrada in (datos.get("resultados") or []):
        if not isinstance(entrada, dict) or entrada.get("relevante") is not True:
            continue
        try:
            indice = int(entrada.get("indice"))
        except (TypeError, ValueError):
            continue
        oposiciones = [o for o in (entrada.get("oposiciones") or []) if o in oposiciones_validas]
        resultados[indice] = {
            "oposiciones": oposiciones or list(oposiciones_validas),
            "motivo": str(entrada.get("motivo") or "").strip()[:300],
        }
    return resultados


# Antes se asumía que un fallo puntual "se reintenta al día siguiente" y
# no merecía reintentos agresivos -- pero eso ya no es del todo cierto
# desde que detectar_avisos_oficiales hace backfill: si el BOE devuelve un
# 502/503/504 transitorio (caída momentánea, no un día completo caído),
# unos pocos reintentos con espera evitan perder ese día del todo, sin
# tener que esperar a la siguiente ejecución. Solo se reintenta en esos
# códigos -- un 4xx (URL mal formada, recurso que no existe) no se arregla
# reintentando, así que falla directo como antes.
_REINTENTOS_TRANSITORIOS_BOE = 3
_CODIGOS_HTTP_REINTENTABLES_BOE = {502, 503, 504}


def _get_json(url, accept="application/json", parser=None, vacio_si_404=False):
    """GET a la API del BOE. Por defecto pide y devuelve JSON; `accept` +
    `parser` permiten otro formato (el endpoint de bloques de texto solo
    sirve XML: con JSON responde 400 "No soportado ningún mime type de la
    cabecera Accept"). `vacio_si_404`: un 404 se devuelve como {} (la
    información no existe, p. ej. no hay BOE ese día) en vez de como fallo."""
    for intento in range(_REINTENTOS_TRANSITORIOS_BOE):
        try:
            resp = requests.get(url, headers={"Accept": accept}, timeout=_TIMEOUT_SEGUNDOS)
            resp.raise_for_status()
            return parser(resp) if parser else resp.json()
        except requests.exceptions.HTTPError as e:
            codigo = e.response.status_code if e.response is not None else None
            if codigo == 404 and vacio_si_404:
                return {}
            si_ultimo_intento = intento == _REINTENTOS_TRANSITORIOS_BOE - 1
            if codigo in _CODIGOS_HTTP_REINTENTABLES_BOE and not si_ultimo_intento:
                espera = (2 ** intento) + random.uniform(0, 1)
                logger.warning(
                    "BOE devolvió %s (intento %s/%s), reintentando en %.1fs: %s",
                    codigo, intento + 1, _REINTENTOS_TRANSITORIOS_BOE, espera, url,
                )
                time.sleep(espera)
                continue
            # Sin traceback: para un 4xx el traceback no aporta nada y el
            # cuerpo de la respuesta del BOE sí suele explicar el motivo
            # (se vio un 400 en bloques de artículo sin causa conocida).
            cuerpo = ""
            if e.response is not None:
                cuerpo = " ".join((e.response.text or "").split())[:300]
            logger.warning("Fallo llamando a la API del BOE (HTTP %s): %s -- %s", codigo, url, cuerpo)
            return None
        except Exception:
            logger.warning("Fallo llamando a la API del BOE: %s", url, exc_info=True)
            return None
    return None


def _buscar_clave(dato, clave):
    """Busca la primera aparición de `clave` en cualquier nivel de un JSON
    anidado (dict/list), sin asumir una ruta fija -- ver nota al principio
    del módulo sobre por qué (formato de la API no verificado byte a
    byte). Devuelve None si no aparece en ningún sitio."""
    if isinstance(dato, dict):
        if clave in dato:
            return dato[clave]
        for valor in dato.values():
            encontrado = _buscar_clave(valor, clave)
            if encontrado is not None:
                return encontrado
    elif isinstance(dato, list):
        for item in dato:
            encontrado = _buscar_clave(item, clave)
            if encontrado is not None:
                return encontrado
    return None


def _buscar_lista(dato, clave):
    """Como _buscar_clave, pero garantiza devolver siempre una lista (vacía
    si no se encuentra o el valor encontrado no es una lista) -- para los
    campos que son colecciones (bloques, versiones, referencias, items del
    sumario)."""
    encontrado = _buscar_clave(dato, clave)
    if isinstance(encontrado, list):
        return encontrado
    return []


def obtener_metadatos_ley(boe_id):
    dato = _get_json(f"{_BASE_URL}/legislacion-consolidada/id/{boe_id}/metadatos")
    if dato is None:
        return None
    return {
        "fecha_actualizacion": _buscar_clave(dato, "fecha_actualizacion"),
        "titulo": _buscar_clave(dato, "titulo"),
    }


def titulo_boe_coincide_con_entrada(titulo_boe, nombre_entrada):
    """Guarda contra erratas en LEYES_VIGILADAS (caso real: la Ley 3/2023
    estaba con el id de la Ley 4/2023). Compara el número de norma
    ("3/2023") del título que devuelve el BOE con el del nombre de la
    entrada. Devuelve False solo si AMBOS tienen números y ninguno coincide;
    sin título del BOE o sin número en el nombre no se puede juzgar (True)."""
    if not titulo_boe or not nombre_entrada:
        return True
    numeros_entrada = set(re.findall(r"\d{1,4}/\d{4}", nombre_entrada))
    numeros_boe = set(re.findall(r"\d{1,4}/\d{4}", str(titulo_boe)))
    if not numeros_entrada or not numeros_boe:
        return True
    return bool(numeros_entrada & numeros_boe)


def obtener_indice_texto_ley(boe_id):
    dato = _get_json(f"{_BASE_URL}/legislacion-consolidada/id/{boe_id}/texto/indice")
    if dato is None:
        return []
    return _buscar_lista(dato, "bloque")


def _versiones_desde_xml(resp):
    """Respuesta XML de /texto/bloque/{id}: <bloque> con una <version
    fecha_publicacion="AAAAMMDD" ...> por cada redacción histórica, cuyo
    contenido son párrafos (<p>, <blockquote>, <table>...). Se devuelve con
    la misma forma que el resto de la API ya usada aquí: {"version":
    [{"fecha_publicacion", "texto"}]}."""
    raiz = ET.fromstring(resp.content)
    versiones = []
    for version in raiz.iter("version"):
        parrafos = (" ".join("".join(hijo.itertext()).split()) for hijo in version)
        versiones.append({
            "fecha_publicacion": version.get("fecha_publicacion") or "",
            "texto": "\n".join(p for p in parrafos if p),
        })
    return {"version": versiones}


def obtener_bloque_texto_ley(boe_id, id_bloque):
    """Texto (con su historial de versiones) de un bloque/artículo concreto
    de una ley. Cada versión trae su fecha_publicacion y el texto vigente
    desde esa fecha -- la versión más reciente es el "texto nuevo" a
    proponer para el temario. Devuelve None si la consulta falló (distinto
    de [] = consulta correcta sin versiones)."""
    dato = _get_json(
        f"{_BASE_URL}/legislacion-consolidada/id/{boe_id}/texto/bloque/{id_bloque}",
        accept="application/xml", parser=_versiones_desde_xml,
    )
    if dato is None:
        return None
    versiones = _buscar_lista(dato, "version")
    return sorted(versiones, key=lambda v: _buscar_clave(v, "fecha_publicacion") or "", reverse=True)


# Valor que devuelve obtener_sumario_dia cuando el sumario de HOY da 404
# (aún sin publicar o sin edición ese día): ni "fallo" (None) ni "sin items".
SUMARIO_AUN_NO_PUBLICADO = object()


def obtener_sumario_dia(fecha_aaaammdd):
    """A diferencia de las demás funciones obtener_*, distingue "la consulta
    falló" (None) de "la consulta fue bien pero no hay items" ([]) -- lo
    necesita detectar_avisos_oficiales para no marcar como revisado un día
    cuyo sumario en realidad no se ha podido consultar (ver
    _DIAS_MAX_BACKFILL más abajo: si un fallo se tratara igual que "sin
    items", ese día se perdería para siempre en vez de reintentarse en la
    siguiente ejecución)."""
    # Un 404 en un día PASADO es "no hubo BOE" (p. ej. los domingos), no un
    # fallo: tratarlo como fallo dejaba la revisión atascada en ese día para
    # siempre y no se miraba ningún sumario posterior. Para HOY sí puede
    # significar "aún no publicado", así que ahí se mantiene como fallo y se
    # reintenta.
    es_dia_pasado = fecha_aaaammdd < datetime.utcnow().strftime("%Y%m%d")
    dato = _get_json(f"{_BASE_URL}/boe/sumario/{fecha_aaaammdd}", vacio_si_404=True)
    if dato is None:
        return None
    if dato == {} and not es_dia_pasado:
        # 404 de HOY: domingo (no hay BOE) o ejecución antes de que se
        # publique (~06:00 UTC). NO es una caída: se reintenta en la
        # siguiente ejecución sin contarlo como problema (ver
        # SUMARIO_AUN_NO_PUBLICADO). Las caídas reales (5xx, timeouts)
        # siguen devolviendo None.
        return SUMARIO_AUN_NO_PUBLICADO
    return _buscar_lista(dato, "item")


def _doc_estado(db):
    return db.collection("config").document("vigilancia_boe")


def _clasificar_aviso(titulo):
    titulo_norm = (titulo or "").lower()
    for palabra in _PALABRAS_TIPO_AVISO:
        if palabra in titulo_norm:
            return _TIPO_POR_PALABRA_CLAVE[palabra]
    return "otro"


def _guardar_aviso_oficial(db, titulo, oposiciones, tipo, fecha_boe, url="", campo_url="url_boe", motivo_ia=None,
                           fecha_confirmada=True):
    # Un único aviso con TODAS las oposiciones afectadas (p. ej. una
    # resolución que menciona a la vez al Cuerpo General Administrativo y
    # al de Gestión) -- así solo hace falta aprobarlo una vez y llega a las
    # páginas/usuarios de cada oposición, en vez de crear un documento
    # duplicado por oposición.
    #
    # url/campo_url (en vez de recibir el `item` del sumario del BOE y
    # extraer la URL por dentro, como antes): así sirve igual para el BOE
    # (el llamador extrae la URL con _buscar_clave ANTES de llamar) y para
    # detectar_avisos_inap (que ya tiene la URL directa del resultado de
    # búsqueda, sin ningún "item" del BOE del que extraerla). El panel admin
    # ya distingue "url_boe" de "url_inap" como dos campos separados del
    # mismo documento (ver blueprints/admin.py).
    resumen = titulo[:500]
    if motivo_ia:
        resumen = f"{titulo[:400]} — {motivo_ia}"[:500]
    db.collection("avisos_oficiales").document().set({
        "oposiciones": oposiciones,
        "tipo": tipo,
        "titulo": titulo[:300],
        "resumen": resumen,
        campo_url: url,
        "fecha_boe": fecha_boe,
        # False = la fecha mostrada es la de DETECCIÓN (la búsqueda web no
        # trajo la de publicación): el panel lo avisa para no darla por buena.
        "fecha_confirmada": bool(fecha_confirmada),
        "fecha_deteccion": datetime.utcnow().isoformat(),
        "estado": "pendiente",
    })


def detectar_avisos_oficiales(db):
    """Revisa el sumario del BOE de hoy (y de cualquier día sin revisar
    desde la última ejecución, ver _fechas_a_revisar) y crea un aviso
    pendiente de revisión por cada publicación relevante para AGE, GACE o
    Auxiliar que no se haya visto ya (deduplicado por id de la disposición
    en el BOE).

    Dos vías de detección, en este orden:
    1. Coincidencia literal del nombre de un cuerpo en el título (rápida,
       gratis, la de siempre) -- ver PALABRAS_CLAVE_OPOSICION.
    2. Para los títulos que NO mencionan ningún cuerpo pero sí un término
       genérico de Administración/empleo público (ver
       _PALABRAS_POSIBLE_RELEVANCIA_TEMARIO), una única llamada a la IA por
       ejecución que decide con más criterio si de verdad puede afectar al
       temario -- pensada para casos como el RD 606/2026, que modificó el
       temario de las 3 oposiciones sin nombrar ningún cuerpo en su
       título."""
    ref_estado = _doc_estado(db)
    estado = ref_estado.get().to_dict() or {}
    ids_ya_vistos = set(estado.get("avisos_ids_vistos") or [])
    fechas = _fechas_a_revisar(estado)

    creados = 0
    ids_nuevos = set()
    candidatos_relevancia = []  # [(item_id, titulo, item, fecha)]
    ultima_fecha_ok = None

    for fecha in fechas:
        items_dia = obtener_sumario_dia(fecha)
        if items_dia is SUMARIO_AUN_NO_PUBLICADO:
            # Sin problema registrado y sin avanzar la fecha revisada: la
            # siguiente ejecución vuelve a intentar este día.
            logger.info("Vigilancia BOE: el sumario de %s aún no está publicado (o no hay BOE ese día), se reintentará", fecha)
            break
        if items_dia is None:
            # La consulta de este día falló (incluso tras los reintentos de
            # _get_json) -- se corta aquí SIN avanzar avisos_ultima_fecha_revisada
            # más allá del último día que sí se pudo consultar, para que la
            # siguiente ejecución reintente este día por el backfill en vez
            # de darlo por revisado sin haberlo mirado de verdad.
            logger.warning(
                "Vigilancia BOE: no se pudo obtener el sumario de %s tras los reintentos, se reintentará en la próxima ejecución",
                fecha,
            )
            _registrar_problema(f"No se pudo consultar el sumario del BOE de {fecha}")
            break
        ultima_fecha_ok = fecha

        for item in items_dia:
            item_id = _buscar_clave(item, "identificador") or _buscar_clave(item, "id")
            titulo = _buscar_clave(item, "titulo") or ""
            if not item_id or item_id in ids_ya_vistos or item_id in ids_nuevos:
                continue

            oposiciones_afectadas = [
                op for op, nombre_cuerpo in PALABRAS_CLAVE_OPOSICION.items()
                if nombre_cuerpo.lower() in titulo.lower()
            ]
            if oposiciones_afectadas:
                tipo = _clasificar_aviso(titulo)
                if tipo == "otro":
                    continue  # menciona el cuerpo pero no parece un aviso de convocatoria/lista/examen
                url_item = _buscar_clave(item, "url_html") or _buscar_clave(item, "url_pdf") or ""
                _guardar_aviso_oficial(db, titulo, oposiciones_afectadas, tipo, fecha, url=url_item)
                creados += 1
                ids_nuevos.add(item_id)
                continue

            titulo_norm = titulo.lower()
            if any(palabra in titulo_norm for palabra in _PALABRAS_POSIBLE_RELEVANCIA_TEMARIO):
                candidatos_relevancia.append((item_id, titulo, item, fecha))

    if len(candidatos_relevancia) > _MAX_CANDIDATOS_RELEVANCIA_IA_POR_CICLO:
        # Tope de coste: un día con muchos títulos que rozan los términos
        # genéricos (ver _PALABRAS_POSIBLE_RELEVANCIA_TEMARIO) no debe
        # traducirse en un prompt sin límite -- se recorta sin más
        # (orden del sumario, no merece la complejidad de "priorizar").
        logger.warning(
            "Vigilancia BOE: %s candidatos para la IA de relevancia, se trunca a %s para controlar el coste",
            len(candidatos_relevancia), _MAX_CANDIDATOS_RELEVANCIA_IA_POR_CICLO,
        )
        candidatos_relevancia = candidatos_relevancia[:_MAX_CANDIDATOS_RELEVANCIA_IA_POR_CICLO]

    if candidatos_relevancia:
        resultados_ia = _clasificar_relevancia_temario_con_ia([c[1] for c in candidatos_relevancia])
        for indice, (item_id, titulo, item, fecha) in enumerate(candidatos_relevancia):
            resultado = resultados_ia.get(indice)
            if not resultado:
                continue
            url_item = _buscar_clave(item, "url_html") or _buscar_clave(item, "url_pdf") or ""
            _guardar_aviso_oficial(
                db, titulo, resultado["oposiciones"], "posible_relevancia_temario", fecha,
                url=url_item, motivo_ia=resultado["motivo"],
            )
            creados += 1
            ids_nuevos.add(item_id)

    if ultima_fecha_ok is None:
        # Ni siquiera el primer día de la ventana se pudo consultar --
        # nada que guardar, la próxima ejecución reintentará esta misma
        # ventana desde el estado actual (sin tocarlo).
        logger.info("Vigilancia BOE (avisos oficiales): 0 avisos nuevos creados (0 días revisados, fallo de consulta)")
        return 0

    if ids_nuevos:
        # Se guarda un histórico acotado (no crecer sin límite) de los
        # últimos IDs vistos, suficiente para deduplicar entre ejecuciones
        # diarias consecutivas.
        ids_ya_vistos = ids_ya_vistos | ids_nuevos
    # avisos_ultima_fecha_revisada avanza hasta el último día que SÍ se
    # pudo consultar (haya o no avisos nuevos en él) para que el backfill
    # de la próxima ejecución no vuelva a mirar estos mismos días -- si se
    # guardara solo dentro del "if ids_nuevos" de arriba, un día sin
    # ninguna novedad relevante se reintentaría cada día siguiente para
    # siempre.
    ref_estado.set({
        "avisos_ids_vistos": list(ids_ya_vistos)[-500:],
        "avisos_ultima_fecha_revisada": ultima_fecha_ok,
    }, merge=True)
    logger.info("Vigilancia BOE (avisos oficiales): %s avisos nuevos creados (hasta %s)", creados, ultima_fecha_ok)
    return creados


def _subbloques_de_tema(db, coleccion, bloque_id, tema_id):
    """Como utils.obtener_subbloques_individuales, pero sin el recorte de
    texto a ~4000 caracteres que hace esa función -- aquí se necesita el
    texto COMPLETO y sin tocar del chunk, porque el guardarraíl de
    generador_diff_temario.py comprueba que el texto a eliminar aparece
    LITERAL en él; un recorte podría cortar justo el pasaje que cambió."""
    ref = db.collection(coleccion).document(bloque_id).collection("temas").document(tema_id).collection("subbloques")
    subbloques = []
    for doc in ref.stream():
        datos = doc.to_dict() or {}
        if not datos.get("texto"):
            continue
        subbloques.append({"chunk_id": doc.id, "titulo": datos.get("titulo", ""), "texto": datos["texto"]})
    return subbloques


# Ventana de deduplicación de _existe_propuesta_pendiente_reciente: si el
# workflow se dispara dos veces seguidas para el mismo cambio (p. ej. un
# reintento manual mientras la ejecución anterior sigue en curso, antes de
# que leyes_fecha_vista se actualice al final), la segunda pasada volvería
# a generar la MISMA propuesta -- 48h es margen de sobra para cualquier
# solape real sin arriesgarse a ocultar un cambio genuino y posterior del
# mismo artículo (fecha_version ya filtra eso por su cuenta; esto es solo
# para el solape entre dos ejecuciones del mismo ciclo).
_HORAS_DEDUP_PROPUESTA_TEMARIO = 48


_MAX_FICHAS_CANDIDATAS_REVISION = 15


def _revisiones_a_mano_abiertas(db, boe_id, id_bloque, oposicion, tema_id):
    """Entradas "Revisar a mano" aún pendientes de este artículo y tema.
    Consulta solo por boe_id (sin índice compuesto) y filtra en Python."""
    abiertas = []
    for doc in db.collection("cambios_temario_propuestos").where("boe_id", "==", boe_id).stream():
        d = doc.to_dict() or {}
        if (d.get("revisar_a_mano") and d.get("estado") == "pendiente" and d.get("id_bloque") == id_bloque
                and d.get("oposicion") == oposicion and d.get("tema_id") == tema_id):
            abiertas.append(doc)
    return abiertas


def _registrar_revision_a_mano(db, config_ley, boe_id, id_bloque, titulo_articulo, texto_nuevo,
                               oposicion, bloque_id, tema_id, subbloques):
    """Cuando la IA no consigue preparar (o verificar) el cambio de un
    artículo, deja una entrada pendiente en cambios_temario_propuestos con
    el texto vigente del BOE y las fichas candidatas del tema, marcada
    "revisar_a_mano": así aparece en Vigilancia BOE -> Cambios de temario
    (con su botón "Preguntar a Claude") en vez de quedar solo en un correo.
    Sin duplicados entre reintentos. Nunca propaga errores."""
    try:
        if _revisiones_a_mano_abiertas(db, boe_id, id_bloque, oposicion, tema_id):
            return False
        db.collection("cambios_temario_propuestos").document().set({
            "oposicion": oposicion, "bloque_id": bloque_id, "tema_id": tema_id, "subbloque_id": "",
            "ley_nombre": config_ley["nombre"], "boe_id": boe_id,
            "fecha_deteccion": datetime.utcnow().isoformat(),
            "resumen": "La IA no pudo preparar este cambio de forma segura: hay que revisar a mano si el temario recoge la versión actual del artículo.",
            "texto_eliminar": "", "texto_anadir": "", "estado": "pendiente",
            "articulo": titulo_articulo, "id_bloque": id_bloque, "subbloque_titulo": "",
            "texto_vigente_boe": texto_nuevo[:_MAX_CHARS_TEXTO_VIGENTE_GUARDADO],
            "requiere_revision": True, "revisar_a_mano": True,
            "motivo_revision": "La IA falló o no superó la verificación: no hay cambio automático que aprobar.",
            "fichas_candidatas": [
                {"chunk_id": sb["chunk_id"], "titulo": sb.get("titulo", "")} for sb in subbloques[:_MAX_FICHAS_CANDIDATAS_REVISION]
            ],
        })
        return True
    except Exception:
        logger.warning("No se pudo registrar la revisión a mano de %s %s", boe_id, id_bloque, exc_info=True)
        return False


def _cerrar_revisiones_a_mano(db, boe_id, id_bloque, oposicion, tema_id):
    """Un reintento posterior sí generó la propuesta: la entrada "Revisar a
    mano" de ese artículo ya no hace falta."""
    try:
        for doc in _revisiones_a_mano_abiertas(db, boe_id, id_bloque, oposicion, tema_id):
            doc.reference.update({
                "estado": "descartado", "revisado_por_email": "automático (el reintento sí pudo procesarlo)",
                "fecha_revision": datetime.utcnow().isoformat(),
            })
    except Exception:
        logger.warning("No se pudo cerrar la revisión a mano de %s %s", boe_id, id_bloque, exc_info=True)


def _existe_propuesta_pendiente_reciente(db, boe_id, subbloque_id):
    """True si ya hay una propuesta pendiente reciente para este mismo
    artículo (boe_id) y este mismo subbloque de temario -- para no crear un
    duplicado en cambios_temario_propuestos si dos ejecuciones se solapan.
    Requiere un índice compuesto en Firestore (boe_id Asc + subbloque_id
    Asc + estado Asc + fecha_deteccion Desc) que hay que crear a mano en la
    consola de Firebase -- ante CUALQUIER fallo de la consulta (incluido
    "falta el índice"), se asume que NO hay duplicado y se deja crear la
    propuesta igual: esta comprobación es una mejora sobre el
    comportamiento anterior, nunca debe poder romper el ciclo completo de
    vigilancia."""
    try:
        limite = (datetime.utcnow() - timedelta(hours=_HORAS_DEDUP_PROPUESTA_TEMARIO)).isoformat()
        coincidencias = list(
            db.collection("cambios_temario_propuestos")
            .where("boe_id", "==", boe_id)
            .where("subbloque_id", "==", subbloque_id)
            .where("estado", "==", "pendiente")
            .where("fecha_deteccion", ">", limite)
            .limit(1)
            .get()
        )
        return bool(coincidencias)
    except Exception:
        logger.warning(
            "No se pudo comprobar si ya existe una propuesta pendiente para boe_id=%s subbloque_id=%s "
            "(¿falta el índice compuesto en Firestore?) -- se crea la propuesta igual",
            boe_id, subbloque_id, exc_info=True,
        )
        return False


def _titulo_articulo(texto, id_bloque):
    """Encabezado legible del artículo ("Artículo 14. Periodo de prueba.")
    para el resumen por correo; si el texto no lo trae, el id del bloque."""
    primera = next((linea.strip() for linea in (texto or "").splitlines() if linea.strip()), "")
    return primera[:120] or str(id_bloque)


def _fecha_aaaammdd(fecha):
    """Solo los dígitos (YYYYMMDD) de una fecha del BOE, para compararla con
    "vigilar_desde" sin depender de si la API la devuelve como "20261119",
    "2026-11-19" o con hora (el formato exacto no está verificado byte a
    byte, ver la nota al principio del módulo)."""
    return re.sub(r"\D", "", str(fecha or ""))[:8]


def _aplicar_propuesta_automaticamente(db, propuesta_id):
    """Aplica al temario una propuesta recién creada de una ley con
    "auto_aplicar" -- misma comprobación y misma transacción que una
    aprobación manual desde el panel (cambios_temario.revisar_propuesta).
    Si no se puede (p. ej. dos propuestas sobre el mismo fragmento y la
    primera ya cambió el texto), la propuesta se queda "pendiente" para
    revisarla a mano -- nunca se fuerza. Devuelve True si se aplicó."""
    from cambios_temario import revisar_propuesta
    from utils import _limpiar_cache_temario

    resultado = revisar_propuesta(
        db, propuesta_id, "aprobado",
        revisor_uid="vigilancia_boe", revisor_email="automático (vigilancia BOE)", automatico=True,
    )
    if "error" in resultado:
        logger.info("Propuesta %s no se pudo aplicar sola, queda pendiente: %s", propuesta_id, resultado["error"])
        return False
    _limpiar_cache_temario()
    return True


_PALABRAS_VACIAS_NORMA = {
    "ley", "leyes", "real", "decreto", "decretos", "legislativo", "texto", "refundido", "por", "que", "regula",
    "regimen", "organica", "orden", "sobre", "para", "del", "las", "los", "con", "una", "este", "esta", "disposicion",
    "disposiciones", "reglamento", "aprueba", "aprueban", "medidas", "urgentes", "general", "estado", "ministerio",
}


def _normalizar_para_comparar(texto):
    import unicodedata
    sin_tildes = "".join(c for c in unicodedata.normalize("NFD", texto or "") if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9/]+", " ", sin_tildes.lower()).strip()


_PATRON_NOMBRE_DE_NORMA = re.compile(
    r"\b(ley|leyes|real decreto|decreto|orden|reglamento|constitucion|resolucion|directiva|tratado|convenio|acuerdo)\b|\d{1,3}/\d{4}"
)


def _parece_nombre_de_norma(titulo_normalizado):
    return bool(_PATRON_NOMBRE_DE_NORMA.search(titulo_normalizado))


def ficha_coincide_con_ley(titulo_ficha, ley_nombre):
    """¿El título de una ficha del temario (que cargar_temario_boe.py rellena
    con el nombre de la norma) corresponde a la ley vigilada? True / False, o
    None si la ficha no tiene título y no se puede juzgar (fichas creadas a
    mano) o si el título es un epígrafe ("1. SELECCIÓN DE PERSONAL") y no el
    nombre de una norma, como en buena parte del temario de AGE. Guarda
    DETERMINISTA contra el cruce entre leyes con el mismo nº de
    artículo (caso real: el art. 47 de la Ley 1/2005 se casó con el art. 47
    de la Ley 42/2007): coincide si comparten el número de la norma ("2/2015")
    o al menos dos palabras distintivas de su nombre."""
    titulo = _normalizar_para_comparar(titulo_ficha)
    if not titulo:
        return None
    ley = _normalizar_para_comparar(ley_nombre)
    numeros_ley = set(re.findall(r"\d{1,3}/\d{4}", ley))
    if numeros_ley and numeros_ley & set(re.findall(r"\d{1,3}/\d{4}", titulo)):
        return True
    palabras_ley = {w for w in ley.split() if len(w) > 3 and w not in _PALABRAS_VACIAS_NORMA and "/" not in w}
    palabras_titulo = {w for w in titulo.split() if len(w) > 3 and "/" not in w}
    if len(palabras_ley & palabras_titulo) >= 2:
        return True
    # Sin coincidencia: solo se puede AFIRMAR que es otra norma si el título
    # parece el nombre de una norma; un epígrafe no dice nada.
    return False if _parece_nombre_de_norma(titulo) else None


# Intentos (días) que se reintenta un artículo que la IA no pudo procesar
# antes de darlo por perdido y avisar.
_MAX_REINTENTOS_NO_PROCESADO = 3


def detectar_cambios_leyes_vigiladas(db):
    """Por cada ley en LEYES_VIGILADAS, comprueba si el BOE la ha
    modificado desde la última vez; si es así, por cada artículo cambiado
    genera (y verifica) una propuesta de cambio para cada tema del temario
    mapeado, y la deja pendiente de revisión en cambios_temario_propuestos.
    Nunca escribe directamente en el temario -- eso solo pasa cuando el
    dueño aprueba la propuesta desde el panel de admin."""
    from generador_diff_temario import generar_propuesta_cambio
    from oposiciones import coleccion_temario

    ref_estado = _doc_estado(db)
    estado = ref_estado.get().to_dict() or {}
    fechas_vistas = estado.get("leyes_fecha_vista") or {}
    primeras_pasadas_hechas = list(estado.get("primera_pasada_hecha") or [])
    reintentos = {k: dict(v) for k, v in (estado.get("reintentos_no_procesado") or {}).items()}

    propuestas_creadas = 0
    leyes_consultadas = leyes_con_cambios = leyes_con_problemas = 0
    aplicadas_automaticamente = []
    # Resultado de cada artículo modificado x tema revisado (para el resumen
    # por correo): así el dueño ve en un solo sitio qué se aplicó, qué
    # espera su revisión y qué cambió en la ley sin afectar al temario.
    resumen_revision = []
    fechas_vistas_actualizadas = dict(fechas_vistas)

    for boe_id, config_ley in LEYES_VIGILADAS.items():
        metadatos = obtener_metadatos_ley(boe_id)
        if not metadatos or not metadatos.get("fecha_actualizacion"):
            _registrar_problema(f"No se pudo consultar el estado de la ley {boe_id}")
            leyes_con_problemas += 1
            continue
        if not titulo_boe_coincide_con_entrada(metadatos.get("titulo"), config_ley["nombre"]):
            # Id equivocado en LEYES_VIGILADAS: vigilarlo generaría propuestas
            # de OTRA ley sobre el tema de esta. No se vigila y se avisa.
            _registrar_problema(
                f"La referencia {boe_id} es «{str(metadatos.get('titulo'))[:90]}» en el BOE, pero está configurada como «{config_ley['nombre'][:60]}»: revisar LEYES_VIGILADAS"
            )
            continue
        fecha_actual = metadatos["fecha_actualizacion"]
        leyes_consultadas += 1
        # "repetir_primera_pasada": una ejecución anterior pudo dar la ley
        # por vista sin haber podido leer sus artículos (la API fallaba).
        # Hasta que una pasada completa funcione, se ignora la fecha vista
        # guardada y se vuelve a aplicar "vigilar_desde".
        repetir_primera_pasada = bool(config_ley.get("repetir_primera_pasada")) and boe_id not in primeras_pasadas_hechas
        fecha_vista = None if repetir_primera_pasada else fechas_vistas.get(boe_id)
        if fecha_vista and fecha_actual <= fecha_vista:
            continue  # sin cambios desde la última vez
        leyes_con_cambios += 1
        # "vigilar_desde" (opcional): para una ley recién añadida a
        # LEYES_VIGILADAS que aún no tiene fecha vista guardada, solo se
        # miran los cambios posteriores a esa fecha. Sin esto, la primera
        # ejecución recorría TODOS sus artículos x temas con una llamada a
        # la IA cada uno, para generar propuestas de cosas que no han
        # cambiado ahora.
        vigilar_desde = "" if fecha_vista else _fecha_aaaammdd(config_ley.get("vigilar_desde"))
        if vigilar_desde and _fecha_aaaammdd(fecha_actual) <= vigilar_desde:
            fechas_vistas_actualizadas[boe_id] = fecha_actual
            if repetir_primera_pasada:
                primeras_pasadas_hechas.append(boe_id)
            continue  # la ley no se ha tocado desde esa fecha

        bloques_indice = obtener_indice_texto_ley(boe_id)
        fallos_seguidos = 0
        lectura_fallida = not bloques_indice
        # Si el día anterior algún artículo de esta ley no se pudo procesar
        # (la IA falló o no superó la verificación), solo se reintentan ESOS
        # artículos: los demás ya se trataron (y puede que ya se aplicaran).
        solo_bloques = set((reintentos.get(boe_id) or {}).get("bloques") or [])
        bloques_no_procesados = set()
        for bloque in bloques_indice:
            id_bloque = _buscar_clave(bloque, "id")
            if not id_bloque or not _PATRON_ID_BLOQUE_ARTICULO.match(id_bloque):
                continue  # disposición u otro bloque que no es un artículo -- ver nota arriba
            if solo_bloques and id_bloque not in solo_bloques:
                continue
            versiones = obtener_bloque_texto_ley(boe_id, id_bloque)
            if versiones is None:
                # La consulta falló. Si fallan varias seguidas, la API no
                # está sirviendo los artículos de esta ley: se corta (en
                # vez de pedir cientos de artículos que van a fallar) y no
                # se da la ley por vista, para reintentarla en la
                # siguiente ejecución sin perder los cambios.
                fallos_seguidos += 1
                if fallos_seguidos >= _FALLOS_SEGUIDOS_MAX_BLOQUES:
                    logger.warning(
                        "Vigilancia BOE: %s artículos seguidos de %s sin poder leerse, se aborta esta ley y se reintenta en la próxima ejecución",
                        fallos_seguidos, boe_id,
                    )
                    lectura_fallida = True
                    break
                continue
            fallos_seguidos = 0
            if not versiones:
                continue
            ultima_version = versiones[0]
            fecha_version = _buscar_clave(ultima_version, "fecha_publicacion") or ""
            if fecha_vista and _fecha_aaaammdd(fecha_version) <= _fecha_aaaammdd(fecha_vista):
                continue  # este bloque en concreto no cambió, aunque la ley sí
            if vigilar_desde and _fecha_aaaammdd(fecha_version) <= vigilar_desde:
                continue  # idem, respecto a "vigilar_desde"
            texto_nuevo = (_buscar_clave(ultima_version, "texto") or "").strip()
            if not texto_nuevo:
                # or "" solo protege contra ausencia/None -- un texto que
                # sea solo espacios o saltos de línea (visto como
                # posibilidad real en una API cuyo formato exacto no se ha
                # podido verificar byte a byte, ver nota al principio del
                # módulo) pasaría ese filtro sin el strip().
                logger.warning("Bloque %s de %s sin texto útil en su última versión, se salta", id_bloque, boe_id)
                continue

            titulo_articulo = _titulo_articulo(texto_nuevo, id_bloque)
            for oposicion, bloque_id, tema_id in config_ley["bloque_tema"]:
                def _anotar(resultado):
                    resumen_revision.append({
                        "ley_nombre": config_ley["nombre"], "tema": f"{oposicion} · {bloque_id}/{tema_id}",
                        "articulo": titulo_articulo, "resultado": resultado,
                    })

                subbloques = _subbloques_de_tema(db, coleccion_temario(oposicion), bloque_id, tema_id)
                if not subbloques:
                    _anotar("tema_vacio")
                    continue
                descartes = []
                propuesta = generar_propuesta_cambio(texto_nuevo, subbloques, config_ley["nombre"], descartes)
                if not propuesta:
                    if "no_procesado" in descartes:
                        bloques_no_procesados.add(id_bloque)
                        _anotar("no_procesado")
                        # Que el fallo de la IA no se quede solo en un correo:
                        # entrada visible en el panel ("Revisar a mano").
                        _registrar_revision_a_mano(
                            db, config_ley, boe_id, id_bloque, titulo_articulo, texto_nuevo,
                            oposicion, bloque_id, tema_id, subbloques,
                        )
                    else:
                        _anotar("sin_coincidencia")
                    continue
                # Un reintento que sí funciona sustituye a la entrada "Revisar a mano".
                _cerrar_revisiones_a_mano(db, boe_id, id_bloque, oposicion, tema_id)
                if _existe_propuesta_pendiente_reciente(db, boe_id, propuesta["chunk_id_afectado"]):
                    _anotar("ya_pendiente")
                    continue
                ref_propuesta = db.collection("cambios_temario_propuestos").document()
                datos_propuesta = {
                    "oposicion": oposicion,
                    "bloque_id": bloque_id,
                    "tema_id": tema_id,
                    "subbloque_id": propuesta["chunk_id_afectado"],
                    "ley_nombre": config_ley["nombre"],
                    "boe_id": boe_id,
                    "fecha_deteccion": datetime.utcnow().isoformat(),
                    "resumen": propuesta["resumen"],
                    "texto_eliminar": propuesta["texto_eliminar"],
                    "texto_anadir": propuesta["texto_anadir"],
                    "estado": "pendiente",
                    # Contexto para revisar el cambio sin ir al BOE (botón
                    # "Preguntar a Claude" del panel): artículo, fragmento
                    # del temario y el texto vigente oficial completo.
                    "articulo": titulo_articulo,
                    "id_bloque": id_bloque,
                    "subbloque_titulo": next((sb["titulo"] for sb in subbloques if sb["chunk_id"] == propuesta["chunk_id_afectado"]), ""),
                    "texto_vigente_boe": texto_nuevo[:_MAX_CHARS_TEXTO_VIGENTE_GUARDADO],
                }
                requiere_revision = bool(propuesta.get("requiere_revision"))
                # Guarda determinista anti-cruces entre leyes: si el título
                # de la ficha no corresponde a la ley vigilada (mismo nº de
                # artículo en otra norma), nunca se aplica sola.
                if ficha_coincide_con_ley(datos_propuesta["subbloque_titulo"], config_ley["nombre"]) is False:
                    requiere_revision = True
                    datos_propuesta["motivo_revision"] = "El título de la ficha no parece de esta ley (posible cruce con otra norma)"
                if requiere_revision:
                    datos_propuesta["requiere_revision"] = True
                ref_propuesta.set(datos_propuesta)
                propuestas_creadas += 1
                # Con el encabezado del artículo cambiado (otro número/título)
                # nunca se aplica sola, aunque la ley tenga "auto_aplicar".
                if config_ley.get("auto_aplicar") and not requiere_revision and _aplicar_propuesta_automaticamente(db, ref_propuesta.id):
                    aplicadas_automaticamente.append(datos_propuesta)
                    _anotar("aplicado")
                else:
                    _anotar("revisar" if requiere_revision else "pendiente")

        if lectura_fallida:
            _registrar_problema(f"No se pudieron leer los artículos de {boe_id}")
            continue  # sin marcar como vista: se reintenta en la próxima ejecución
        if bloques_no_procesados:
            intento = int((reintentos.get(boe_id) or {}).get("n", 0)) + 1
            if intento < _MAX_REINTENTOS_NO_PROCESADO:
                # No se da la ley por vista: mañana se reintentan solo estos
                # artículos (antes el correo decía "se reintenta" pero la ley
                # se marcaba como vista y no volvía a mirarse nunca).
                reintentos[boe_id] = {"n": intento, "bloques": sorted(bloques_no_procesados)}
                continue
            logger.warning("Vigilancia BOE: %s sigue sin procesarse tras %s intentos (%s), se da por perdido",
                           boe_id, intento, sorted(bloques_no_procesados))
            _registrar_problema(f"{boe_id}: {len(bloques_no_procesados)} artículos no se pudieron procesar tras {intento} intentos")
        reintentos.pop(boe_id, None)
        fechas_vistas_actualizadas[boe_id] = fecha_actual
        if repetir_primera_pasada:
            primeras_pasadas_hechas.append(boe_id)

    # Resumen de esta revisión para el panel (explica por qué «Cambios de
    # temario» puede estar vacío: el BOE tarda en consolidar las reformas).
    ref_estado.set({"ultima_revision_leyes": {
        "fecha": datetime.utcnow().isoformat(), "leyes_vigiladas": len(LEYES_VIGILADAS),
        "consultadas": leyes_consultadas, "con_cambios": leyes_con_cambios, "con_problemas": leyes_con_problemas,
        "propuestas_nuevas": propuestas_creadas,
    }}, merge=True)
    if fechas_vistas_actualizadas != fechas_vistas:
        ref_estado.set({"leyes_fecha_vista": fechas_vistas_actualizadas}, merge=True)
    if primeras_pasadas_hechas != list(estado.get("primera_pasada_hecha") or []):
        ref_estado.set({"primera_pasada_hecha": primeras_pasadas_hechas}, merge=True)
    if reintentos != (estado.get("reintentos_no_procesado") or {}):
        ref_estado.set({"reintentos_no_procesado": reintentos}, merge=True)
    resto = [r for r in resumen_revision if r["resultado"] not in ("aplicado", "ya_pendiente")]
    # Solo se escribe al dueño si hay algo ACCIONABLE (aplicado solo, pendiente
    # de su revisión, a revisar con cuidado o que no se pudo procesar): los
    # artículos que cambiaron en la ley pero no están en el temario son solo
    # informativos (van contados en el informe semanal) y no justifican un correo.
    accionable = [r for r in resto if r["resultado"] in ("pendiente", "revisar", "no_procesado")]
    if aplicadas_automaticamente or accionable:
        destinatario = os.getenv("ADMIN_ALERT_EMAIL") or os.getenv("BREVO_FROM_EMAIL", "dominatuopo@gmail.com")
        enviar_email_alerta_cambios_temario_aplicados(destinatario, aplicadas_automaticamente, resto)
    logger.info(
        "Vigilancia BOE (cambios de temario): %s propuestas nuevas creadas (%s aplicadas automáticamente)",
        propuestas_creadas, len(aplicadas_automaticamente),
    )
    return propuestas_creadas


def verificar_bloque_temas_referenciados(db):
    """Chequeo de salud de LEYES_VIGILADAS: comprueba que cada
    (oposicion, bloque_id, tema_id) referenciado sigue existiendo en el
    temario con contenido real. Si algún día se reestructura el temario
    (se renumeran o se borran bloques/temas) esas entradas dejarían de
    generar propuestas para siempre sin que nadie se entere -- no fallan,
    simplemente `_subbloques_de_tema` empieza a devolver una lista vacía y
    `detectar_cambios_leyes_vigiladas` las salta en silencio. Este chequeo
    lo detecta y lo deja guardado para poder avisar desde el panel de
    admin, sin tener que repetir la comprobación en cada carga de esa
    pestaña. No modifica el temario ni LEYES_VIGILADAS, solo lee."""
    from oposiciones import coleccion_temario

    faltantes = []
    vistos = set()
    for config_ley in LEYES_VIGILADAS.values():
        for oposicion, bloque_id, tema_id in config_ley["bloque_tema"]:
            clave = (oposicion, bloque_id, tema_id)
            if clave in vistos:
                continue
            vistos.add(clave)
            subbloques = _subbloques_de_tema(db, coleccion_temario(oposicion), bloque_id, tema_id)
            if not subbloques:
                faltantes.append({"oposicion": oposicion, "bloque_id": bloque_id, "tema_id": tema_id})

    _doc_estado(db).set({
        "temas_faltantes": faltantes,
        "temas_faltantes_fecha": datetime.utcnow().isoformat(),
    }, merge=True)
    if faltantes:
        logger.warning("Vigilancia BOE: %s temas referenciados en LEYES_VIGILADAS ya no existen: %s", len(faltantes), faltantes)
    return faltantes
