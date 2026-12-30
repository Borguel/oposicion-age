"""Datos verificados de los Cuerpos Generales de la Administración de Justicia para el blog (borrador).

Cada bloque lleva su FUENTE oficial y la fecha a la que corresponde. No se estima ni recalcula nada que no sea una suma
explícita y rotulada como «cálculo ilustrativo». Documentos leídos el 14-12-2026 (BOE, Ministerio de Hacienda -SEPG-,
BOPA, Gobierno de Aragón, BOCM, DOGV y mjusticia.gob.es). Ver docs/pendientes-justicia.md.

Cuerpos: GESTION (Gestión Procesal y Administrativa, A2), TRAMITACION (Tramitación Procesal y Administrativa, C1),
AUXILIO (Auxilio Judicial, C2).
"""
import json
import os

RAIZ = os.path.dirname(os.path.abspath(__file__))
ORDEN = ("GESTION", "TRAMITACION", "AUXILIO")

# ---------------------------------------------------------------------------
# Retribuciones
# ---------------------------------------------------------------------------
FUENTE_RETRIB = ("Cuantías retributivas año 2026 y 2025 (Real Decreto-ley 14/2025, de 2 de diciembre), Secretaría de Estado de "
                 "Presupuestos y Gastos, Ministerio de Hacienda; Ley 31/2022 (BOE-A-2022-22128), art. 28.Tres")
# Sueldo anual (12 mensualidades), art. 28.Tres.1.b Ley 31/2022 prorrogada y actualizada por el RDL 14/2025
SUELDO_ANUAL = {
    "GESTION": {2026: 16640.16, 2025: 16394.28, 2023: 15453.60},
    "TRAMITACION": {2026: 13677.00, 2025: 13474.92, 2023: 12701.76},
    "AUXILIO": {2026: 12405.60, 2025: 12222.24, 2023: 11520.96},
}
# Complemento general del puesto (CGP) anual 2026 por (tipo, subtipo), art. 28.Tres.3.b
CGP_2026 = {
    "GESTION": [("I", "A", 4982.40), ("I", "B", 5951.52), ("II", "A", 4587.24), ("II", "B", 5556.72), ("III", "A", 4390.20),
                ("III", "B", 5359.20), ("IV", "C", 4192.92), ("IV", "D", 4390.56)],
    "TRAMITACION": [("I", "A", 4324.44), ("I", "B", 5293.68), ("II", "A", 3929.76), ("II", "B", 4899.12), ("III", "A", 3732.36),
                    ("III", "B", 4701.48), ("IV", "C", 3535.32)],
    "AUXILIO": [("I", "A", 3396.96), ("I", "B", 4366.32), ("II", "A", 3001.68), ("II", "B", 3971.16), ("III", "A", 2804.52),
                ("III", "B", 3774.24), ("IV", "C", 2607.36)],
}
# Tipos de puesto (Real Decreto 1033/2007, anexo I)
TIPOS_PUESTO = [
    ("I", "Madrid y Barcelona (ciudades) y otras localidades atendidas por magistrados en las provincias de Madrid y Barcelona."),
    ("II", "Bilbao, Las Palmas de Gran Canaria, Málaga, Palma de Mallorca, Santa Cruz de Tenerife, Sevilla, Valencia y Zaragoza, y otras localidades atendidas por magistrados en sus provincias."),
    ("III", "Poblaciones no incluidas en los tipos I y II."),
    ("IV", "Oficinas de Justicia en municipios de más de 7.000 habitantes, o de 7.000 o menos dotadas por carga de trabajo."),
]
SUBTIPOS_PUESTO = [
    ("A", "Servicios comunes de la Oficina judicial, unidades administrativas, Oficinas del Registro Civil y Oficina Fiscal."),
    ("B", "Puestos en la dirección o subdirección de los Institutos de Medicina Legal y del INTCF o sus departamentos."),
    ("C", "Cuerpos y escalas a extinguir de Gestión y Tramitación y Auxilio Judicial en Oficinas de Justicia en municipios."),
    ("D", "Secretaría de Oficinas de Justicia en municipios servidas por Gestión o la escala a extinguir."),
]
# Importes MENSUALES oficiales de 2026 en Asturias (BOPA núm. 132, 10-07-2026, cód. 2026-05918, anexo VI)
ASTURIAS_2026 = {
    "fuente": "Acuerdo de 6 de julio de 2026 del Consejo de Gobierno del Principado de Asturias (BOPA núm. 132, 10-07-2026, cód. 2026-05918), anexo VI",
    "GESTION": {"sueldo": 1386.68, "trienio": 69.33, "cgp_iii_a": 365.85, "cgp_iii_b": 446.60, "cgp_iv_c": 349.41,
                "extra_iii": 454.45, "ce_base": 1011.43, "paga_adicional": 506.70},
    "TRAMITACION": {"sueldo": 1139.75, "trienio": 56.99, "cgp_iii_a": 311.03, "cgp_iii_b": 391.79, "cgp_iv_c": 294.61,
                    "extra_iii": 410.65, "ce_base": 879.97, "paga_adicional": 442.60},
    "AUXILIO": {"sueldo": 1033.80, "trienio": 51.69, "cgp_iii_a": 233.71, "cgp_iii_b": 314.52, "cgp_iv_c": 217.28,
                "extra_iii": 344.84, "ce_base": 850.64, "paga_adicional": 413.71},
}
# Importes MENSUALES oficiales de 2026 en Aragón (Gobierno de Aragón, tabla de retribuciones de Justicia 2026, 1,5 %)
ARAGON_2026 = {
    "fuente": "Gobierno de Aragón, «Tabla retribuciones 2026, subida 1,5 %, Justicia» (aragon.es)",
    "GESTION": {"sueldo": 1386.68, "trienio": 69.34, "cgp_iii_a": 365.85, "cat": 912.60, "extra_iii": 456.28, "paga_adicional": 499.62},
    "TRAMITACION": {"sueldo": 1139.76, "trienio": 56.98, "cgp_iii_a": 311.04, "cat": 857.00, "extra_iii": 412.30, "paga_adicional": 436.41},
    "AUXILIO": {"sueldo": 1033.80, "trienio": 51.69, "cgp_iii_a": 233.71, "cat": 828.00, "extra_iii": 346.22, "paga_adicional": 407.95},
}
INCREMENTOS = [
    ("2025", "2,5 % sobre las retribuciones de 31-12-2024, con efectos de 01-01-2025", "Real Decreto-ley 14/2025, de 2 de diciembre (BOE-A-2025-24445)"),
    ("2026", "1,5 % sobre las retribuciones de 31-12-2025, con efectos de 01-01-2026", "Real Decreto-ley 14/2025 (BOE-A-2025-24445)"),
    ("2026 (condicionado)", "+0,5 % consolidable si el IPC de 2026 es igual o superior al 1,5 %; a 14-12-2026 no está aprobado ni es aplicable",
     "Real Decreto-ley 14/2025 y Acuerdo Marco (BOE-A-2026-2883)"),
    ("2027", "hasta un 4,5 % sobre las retribuciones de 31-12-2026, con efectos de 01-01-2027", "Real Decreto-ley 37/2026, de 17 de noviembre (BOE-A-2026-24119)"),
]
ENLACES_RETRIB = [
    ("Cuantías retributivas 2026 (SEPG, Ministerio de Hacienda)", "https://www.sepg.pap.hacienda.gob.es/sitios/sepg/es-ES/CostesPersonal/EstadisticasInformes/paginas/retribucionespersonalfuncionario.aspx"),
    ("Ley 31/2022 consolidada (BOE-A-2022-22128)", "https://www.boe.es/buscar/pdf/2022/BOE-A-2022-22128-consolidado.pdf"),
    ("Real Decreto-ley 14/2025 (BOE-A-2025-24445)", "https://boe.es/boe/dias/2025/12/03/pdfs/BOE-A-2025-24445.pdf"),
    ("Real Decreto 1033/2007, puestos tipo (BOE-A-2007-15788)", "https://www.boe.es/buscar/pdf/2007/BOE-A-2007-15788-consolidado.pdf"),
    ("Ley Orgánica del Poder Judicial, arts. 515 a 519 (BOE-A-1985-12666)", "https://www.boe.es/buscar/pdf/1985/BOE-A-1985-12666-consolidado.pdf"),
]


def mensual(importe_anual):
    """Importe mensual (12 mensualidades) a partir de la cuantía anual oficial."""
    return round(importe_anual / 12, 2)


def ejemplo_mensual_asturias(cuerpo):
    """Cálculo ilustrativo: sueldo + CGP tipo III-A + complemento específico del puesto base en Asturias 2026 (importes oficiales)."""
    d = ASTURIAS_2026[cuerpo]
    return round(d["sueldo"] + d["cgp_iii_a"] + d["ce_base"], 2)


# ---------------------------------------------------------------------------
# Oferta de Empleo Público 2026 (Real Decreto 387/2026, de 6 de mayo, BOE-A-2026-9946, BOE 07-05-2026, anexo II)
# ---------------------------------------------------------------------------
FUENTE_OEP = "Real Decreto 387/2026, de 6 de mayo, por el que se aprueba la oferta de empleo público del ejercicio 2026 (BOE-A-2026-9946, 07-05-2026), anexo II"
# (cupo general, reserva discapacidad, total)
OEP_2026_LIBRE = {"GESTION": (592, 66, 658), "TRAMITACION": (909, 101, 1010), "AUXILIO": (301, 34, 335)}
OEP_2026_LIBRE_MINISTERIO = {"GESTION": (131, 15, 146), "TRAMITACION": (197, 22, 219), "AUXILIO": (63, 7, 70)}
OEP_2026_LIBRE_CCAA = {"GESTION": (461, 51, 512), "TRAMITACION": (712, 79, 791), "AUXILIO": (238, 27, 265)}
OEP_2026_PI = {"GESTION": (296, 33, 329), "TRAMITACION": (454, 51, 505), "AUXILIO": None}
OEP_2026_PI_MINISTERIO = {"GESTION": (66, 7, 73), "TRAMITACION": (98, 11, 109)}
OEP_2026_PI_CCAA = {"GESTION": (230, 26, 256), "TRAMITACION": (356, 40, 396)}
OEP_2025 = {"GESTION": 725, "TRAMITACION": 1155, "AUXILIO": 425}  # Real Decreto 651/2025 (turno libre)
OEP_2026_ART_3_4 = ("las convocatorias deberán publicarse en el mismo año natural de la publicación en el «Boletín Oficial del Estado» de la oferta de "
                    "empleo público (art. 3.4 del Real Decreto 387/2026, que cita el art. 108.2 del Real Decreto-ley 6/2023)")

# ---------------------------------------------------------------------------
# Convocatoria 2026 (BOE núm. 323, de 30-12-2026): la vigente. Cifras leídas de la orden y de su anexo II.
# ---------------------------------------------------------------------------
CONVOCATORIA_2026 = {
    "orden": "Orden PJC/1411/2026, de 21 de diciembre", "corta": "Orden PJC/1411/2026", "boe": "BOE-A-2026-27553",
    "fecha": "30-12-2026", "url": "https://www.boe.es/boe/dias/2026/12/30/pdfs/BOE-A-2026-27553.pdf",
    # Calculado por nosotros: 20 días hábiles desde el día siguiente al BOE (base 4.7), sin contar sábados,
    # domingos, 01-01-2027 ni 06-01-2027. La orden no publica una fecha literal.
    "fin_plazo_iso": "2027-01-29", "fin_plazo": "29-01-2027", "fin_plazo_texto": "29 de enero de 2027",
}
PI_2026 = {
    "GESTION": {"orden": "Orden PJC/1406/2026, de 21 de diciembre", "boe": "BOE-A-2026-27548", "fecha": "30-12-2026",
                "url": "https://www.boe.es/boe/dias/2026/12/30/pdfs/BOE-A-2026-27548.pdf", "tasa": ("11,67", "5,84"), "temas": 35,
                "desde": "Tramitación Procesal y Administrativa", "titulo": "Licenciatura, Grado, Diplomatura, Ingeniería Técnica, Arquitectura Técnica o equivalente"},
    "TRAMITACION": {"orden": "Orden PJC/1407/2026, de 21 de diciembre", "boe": "BOE-A-2026-27549", "fecha": "30-12-2026",
                    "url": "https://www.boe.es/boe/dias/2026/12/30/pdfs/BOE-A-2026-27549.pdf", "tasa": ("7,79", "3,90"), "temas": 20,
                    "desde": "Auxilio Judicial", "titulo": "Bachillerato o equivalente"},
}
# Anexo II de la Orden PJC/1411/2026: (ámbito, (general, reserva) de Gestión, Tramitación y Auxilio)
AMBITOS_2026 = [
    ("Andalucía", (41, 9), (46, 4), (44, 5)),
    ("Aragón", (17, 3), (27, 3), (28, 4)),
    ("Asturias", (0, 0), (13, 2), (17, 2)),
    ("Canarias", (10, 1), (27, 3), (4, 0)),
    ("Cantabria", (9, 1), (12, 2), (7, 1)),
    ("Cataluña", (66, 9), (104, 14), (12, 1)),
    ("Comunidad Valenciana", (26, 4), (97, 12), (54, 6)),
    ("Galicia", (3, 0), (23, 2), (20, 2)),
    ("La Rioja", (5, 0), (6, 0), (6, 1)),
    ("Madrid", (269, 22), (333, 35), (24, 2)),
    ("Navarra", (15, 2), (24, 2), (6, 1)),
    ("País Vasco", (0, 0), (0, 0), (16, 2)),
    ("Ministerio de la Presidencia, Justicia y Relaciones con las Cortes", (131, 15), (197, 22), (63, 7)),
]

# ---------------------------------------------------------------------------
# Promoción interna de la OEP 2025 (convocatorias anteriores; las vigentes están en PI_2026)
# ---------------------------------------------------------------------------
PROMOCION_INTERNA = {
    "TRAMITACION": {"orden": "Orden PJC/1550/2025, de 22 de diciembre", "boe": "BOE-A-2025-27054", "fecha": "30-12-2025", "plazas": (520, 58, 578),
                    "tasa": ("7,79", "3,90"), "temas": 20, "requisito": "ser funcionario de carrera del Cuerpo de Auxilio Judicial con al menos dos años de antigüedad",
                    "titulo": "Bachillerato o equivalente"},
    "GESTION": {"orden": "Orden PJC/1572/2025, de 22 de diciembre", "boe": "BOE-A-2026-85", "fecha": "02-01-2026", "plazas": (327, 36, 363),
                "tasa": ("11,67", "5,84"), "temas": 35, "requisito": "ser funcionario de carrera del Cuerpo de Tramitación Procesal y Administrativa con al menos dos años de antigüedad",
                "titulo": "Licenciatura, Grado, Diplomatura, Ingeniería Técnica, Arquitectura Técnica o equivalente"},
}
PI_EJERCICIO = {"preguntas": 100, "reserva": 4, "minutos": 110, "acierto": 1, "fallo": 0.25, "maximo": 100, "minimo": 50, "concurso_maximo": 65}

# ---------------------------------------------------------------------------
# Tras aprobar (Real Decreto 1451/2005, BOE-A-2005-21264; bases de la Orden PJC/64/2024 y PJC/1549/2025)
# ---------------------------------------------------------------------------
PROCESO_PJC64 = {
    "GESTION": {"relacion": "Orden PJC/294/2026 (BOE-A-2026-7217), modificada por la Orden PJC/1228/2026 (BOE-A-2026-24020)", "oferta": "Orden PJC/1229/2026 (BOE-A-2026-24021), corregida por la Orden PJC/1267/2026 (BOE-A-2026-24836)"},
    "TRAMITACION": {"relacion": "Orden PJC/1015/2025 (BOE-A-2025-18316), modificada por la Orden PJC/1230/2026 (BOE-A-2026-24022)", "oferta": "Orden PJC/1231/2026 (BOE-A-2026-24023), corregida por la Orden PJC/1268/2026 (BOE-A-2026-24837)"},
    "AUXILIO": {"relacion": "Orden PJC/1014/2025 (BOE-A-2025-18315), modificada por la Orden PJC/1226/2026 (BOE-A-2026-24018)", "oferta": "Orden PJC/1227/2026 (BOE-A-2026-24019)"},
}

# ---------------------------------------------------------------------------
# Concurso de traslados y bolsas de interinos
# ---------------------------------------------------------------------------
CONCURSO_TRASLADOS = {
    "convocatoria": "Orden PJC/1253/2025, de 27 de octubre (BOE-A-2025-22538, BOE 07-11-2025)",
    "resolucion": "Orden PJC/427/2026, de 20 de abril (BOE-A-2026-9708)",
    "plazo": "siete días hábiles desde el día siguiente a la publicación en el BOE, por vía telemática",
    "maximo_peticiones": 200,
    "antiguedad": "2 puntos por año completo de servicios en el cuerpo, máximo 60 puntos",
    "lengua": "conocimiento oral y escrito de la lengua oficial propia, hasta 12 puntos",
    "espera": "no se puede participar hasta que pasen dos años desde la resolución del concurso en que se obtuvo el último destino definitivo (art. 46.1 del Real Decreto 1451/2005)",
    "ceses": "Tramitación el 8 de mayo de 2026 y Gestión y Auxilio Judicial el 12 de mayo de 2026",
}
