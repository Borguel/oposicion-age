"""Catálogo de oposiciones soportadas por la web.

Añadir una oposición nueva (tras subir su temario con cargar_temario_boe.py)
es solo cuestión de añadir una entrada aquí con el nombre de su colección de
Firestore -- todo el backend (rutas, generación de tests, chat, Stripe) usa
este catálogo en vez de tener "Temario AGE" escrito a fuego.
"""

OPOSICIONES = {
    "AGE": {
        "nombre": "Cuerpo General Administrativo del Estado (AGE, C1)",
        "coleccion_temario": "Temario AGE",
        # Formato real de la 1ª parte (cuestionario test) del ejercicio único,
        # según el Anexo III de la convocatoria 2025 (ver
        # datos_examenes/datos_convocatoria_AGE.json) -- usado para el botón
        # "Simulacro oficial" de un clic en /test-oficial/. La convocatoria no
        # fija un tiempo específico para esta primera parte por separado (el
        # límite de 100 minutos publicado es solo de la 2ª parte, el supuesto
        # práctico, que esta web no genera), así que "minutos" queda sin
        # valor real documentado en vez de inventarse uno.
        "simulacro_oficial": {"num_preguntas": 70, "minutos": None},
    },
    "GACE": {
        "nombre": "Cuerpo de Gestión de la Administración Civil del Estado (GACE, A2)",
        "coleccion_temario": "Temario GACE",
        # 1er ejercicio (test) según el Anexo VII de la convocatoria 2025
        # (ver datos_examenes/datos_convocatoria_GACE.json): 100 preguntas,
        # 90 minutos.
        "simulacro_oficial": {"num_preguntas": 100, "minutos": 90},
    },
    "AUXILIAR": {
        "nombre": "Cuerpo General Auxiliar de la Administración del Estado (Auxiliar, C2)",
        "coleccion_temario": "Temario Auxiliar",
        # Ejercicio único (ambas partes, ver datos_examenes/datos_convocatoria_AUXILIAR.json):
        # 60 preguntas (1ª parte: 30 del bloque I + 30 psicotécnicas) + 50
        # preguntas (2ª parte, bloque II) = 110 preguntas, 90 minutos para las
        # dos partes juntas. El frontend deja elegir si se incluyen o no las
        # psicotécnicas (ver utils.tiene_preguntas_psicotecnicas) antes de
        # lanzar el simulacro.
        "simulacro_oficial": {"num_preguntas": 110, "minutos": 90},
    },
    "METRO": {
        "nombre": "Agente de Movilidad - Metro de Madrid",
        "coleccion_temario": "Temario Metro",
        # Sin exámenes oficiales pasados cargados todavía (a diferencia de
        # AGE/GACE/Auxiliar) -- sin datos verificados no se ofrece el botón
        # "Simulacro oficial" (ver frontend/test-oficial/script.js, que
        # oculta el botón si este campo es None).
        "simulacro_oficial": None,
        # Oposición dada de alta solo para un grupo cerrado de usuarios (no
        # es una de las oposiciones de Estado en las que se basa la web).
        # No aparece en el selector público (frontend/assets/oposicion.js)
        # ni en /oposiciones-disponibles salvo para quien ya tenga una
        # entrada en suscripciones.METRO -- se activa a mano por usuario
        # desde el panel admin (PATCH /admin/api/usuarios/<uid>/plan).
        "oculta": True,
    },
    # Auxiliar Administrativo del Ayuntamiento de Las Rozas de Madrid (LI-01/2024, oposición libre, C2). Oposición
    # PRIVADA (como Metro): solo para quien la tenga concedida desde el panel admin; no hay blog, guía, sitemap ni
    # selector público. Temario: Anexo I de las bases (25 temas), ver especificaciones_temario/rozas_aux.py.
    # 1.er ejercicio: test de 80 preguntas (tres opciones en el examen real), 80 minutos, +0,25 por acierto y −0,10
    # por error (base 8.2) = penalización de 0,4 aciertos por fallo. Sin exámenes oficiales cargados: sin simulacro.
    "AUXILIAR_ROZAS": {
        "nombre": "Auxiliar Administrativo - Ayuntamiento de Las Rozas (C2)",
        "coleccion_temario": "Temario Auxiliar Las Rozas",
        "simulacro_oficial": None,
        "oculta": True,
        "penalizacion_fallo": 0.4,
        "num_opciones": 3,  # el examen real tiene 3 respuestas por pregunta: ver utils.reducir_opciones_pregunta
    },
    # --- Cuerpos Generales de la Administración de Justicia (turno libre) ---------------------
    # Programa oficial: Orden PJC/1411/2026 (BOE 30-12-2026), Anexo VI (el mismo que en la PJC/1549/2025). PÚBLICAS desde el 14-12-2026
    # (antes ocultas, como METRO). Para volver a ocultarlas: añadir "oculta": True y mover la entrada de
    # OPOSICIONES a OPOSICIONES_OCULTAS en frontend/assets/oposicion.js.
    "AUXILIO_JUDICIAL": {
        "nombre": "Cuerpo de Auxilio Judicial de la Administración de Justicia (C2)",
        "coleccion_temario": "Temario Auxilio Judicial",
        # 1.er ejercicio (test) de la Orden PJC/1411/2026, anexo V.a) 1.1: 100 preguntas ordinarias (+4 de
        # reserva que solo puntúan si se anula alguna). Desde la Orden PJC/1411/2026 dura 110 minutos (antes 100).
        "simulacro_oficial": {"num_preguntas": 100, "minutos": 110},
        "penalizacion_fallo": 0.25,
    },
    "TRAMITACION_PROCESAL": {
        "nombre": "Cuerpo de Tramitación Procesal y Administrativa de la Administración de Justicia (C1)",
        "coleccion_temario": "Temario Tramitación Procesal",
        # 1.er ejercicio (test) de la Orden PJC/1411/2026, anexo IV 1.1: 100 preguntas ordinarias (+4 de
        # reserva que solo puntúan si se anula alguna). Desde la Orden PJC/1411/2026 dura 110 minutos (antes 100).
        "simulacro_oficial": {"num_preguntas": 100, "minutos": 110},
        "penalizacion_fallo": 0.25,
    },
    "GESTION_PROCESAL": {
        "nombre": "Cuerpo de Gestión Procesal y Administrativa de la Administración de Justicia (A2)",
        "coleccion_temario": "Temario Gestión Procesal",
        # 1.er ejercicio (test) de la Orden PJC/1411/2026, anexo III 1.1: 100 preguntas ordinarias (+4 de
        # reserva que solo puntúan si se anula alguna). Desde la Orden PJC/1411/2026 dura 110 minutos (antes 100).
        "simulacro_oficial": {"num_preguntas": 100, "minutos": 110},
        "penalizacion_fallo": 0.25,
    },
}

OPOSICION_POR_DEFECTO = "AGE"

# Fracción del valor de un acierto que descuenta cada fallo en el examen real. AGE, GACE y Auxiliar: un
# tercio (datos_examenes/datos_convocatoria_*.json). Cuerpos de Justicia: 0,15 puntos sobre 0,60 por acierto
# = un cuarto (Orden PJC/1549/2025, anexos III-V). Con ambas fracciones, aprobar en el primer ejercicio
# equivale a sacar un 5 sobre 10 (30 de 60 puntos en Justicia).
PENALIZACION_FALLO_POR_DEFECTO = 1 / 3


def penalizacion_fallo(oposicion):
    """Fracción de acierto que resta cada fallo en la oposición (por defecto, un tercio)."""
    datos = OPOSICIONES.get(oposicion) or {}
    return datos.get("penalizacion_fallo", PENALIZACION_FALLO_POR_DEFECTO)


def num_opciones(oposicion):
    """Respuestas por pregunta del examen real (4 por defecto; 3 en Las Rozas)."""
    datos = OPOSICIONES.get(oposicion) or {}
    return datos.get("num_opciones", 4)


def oposicion_valida(oposicion):
    return oposicion in OPOSICIONES


def es_oculta(oposicion):
    """Oposición privada: solo se concede a mano desde el panel de admin."""
    return bool((OPOSICIONES.get(oposicion) or {}).get("oculta"))


def coleccion_temario(oposicion):
    datos = OPOSICIONES.get(oposicion) or OPOSICIONES[OPOSICION_POR_DEFECTO]
    return datos["coleccion_temario"]


def coleccion_examenes_oficiales(oposicion):
    if not oposicion_valida(oposicion):
        oposicion = OPOSICION_POR_DEFECTO
    return f"examenes_oficiales_{oposicion}"


def coleccion_psicotecnico(oposicion):
    """Colección de la prueba psicotécnica (razonamiento verbal/espacial) de
    una oposición -- hoy solo Metro (ver cargar_psicotecnico_metro.py). Vive
    aparte de examenes_oficiales_<oposicion> a propósito: en Metro el
    ejercicio aptitudinal se hace COMPLETO Y POR SEPARADO del resto del
    proceso (nunca mezclado con preguntas de temario, a diferencia de
    Auxiliar -- ver utils.tiene_preguntas_psicotecnicas), así que tiene su
    propia página (/test-psicotecnico/) en vez de ser un filtro dentro de
    Test Oficial."""
    if not oposicion_valida(oposicion):
        oposicion = OPOSICION_POR_DEFECTO
    return f"psicotecnico_{oposicion}"
