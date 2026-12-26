"""Informe semanal por correo al dueño: lo que hay que mirar (si hay algo) y
cuatro datos de la semana; si todo está bien, un "todo en orden" corto.

Objetivo: que el dueño no tenga que entrar a ningún panel para saber si la web
va bien. Solo lectura sobre Firestore (más un pequeño registro de eventos
semanales que escriben las tareas automáticas)."""
import logging
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

_DOC_EVENTOS = ("config", "eventos_semana")
_DIAS_EVENTOS = 14


def registrar_evento(db, clave, cantidad=1):
    """Suma `cantidad` al contador diario de un evento (p. ej. correcciones de
    Stripe) para el informe semanal. Best-effort: nunca rompe a quien llama."""
    try:
        if not cantidad:
            return
        hoy = datetime.utcnow().strftime("%Y-%m-%d")
        ref = db.collection(_DOC_EVENTOS[0]).document(_DOC_EVENTOS[1])
        datos = ref.get().to_dict() or {}
        eventos = dict(datos.get("eventos") or {})
        por_dia = dict(eventos.get(clave) or {})
        por_dia[hoy] = int(por_dia.get(hoy, 0)) + int(cantidad)
        corte = (datetime.utcnow() - timedelta(days=_DIAS_EVENTOS)).strftime("%Y-%m-%d")
        eventos[clave] = {d: n for d, n in por_dia.items() if d >= corte}
        ref.set({"eventos": eventos})
    except Exception:
        logger.warning("No se pudo registrar el evento %s", clave, exc_info=True)


def _eventos_ultimos_7_dias(db, clave):
    datos = db.collection(_DOC_EVENTOS[0]).document(_DOC_EVENTOS[1]).get().to_dict() or {}
    corte = (datetime.utcnow() - timedelta(days=7)).strftime("%Y-%m-%d")
    return sum(int(n) for d, n in ((datos.get("eventos") or {}).get(clave) or {}).items() if d >= corte)


def construir_informe(db):
    """Devuelve (accionables, datos): listas de frases ya redactadas.
    `accionables` vacío = todo en orden."""
    from exportar_temario import _leer_temario, informe_coherencia
    from tope_gasto_ia import tope_diario_eur

    accionables = []
    datos = []
    hace_7d = (datetime.utcnow() - timedelta(days=7)).isoformat()

    # --- Temario: propuestas
    pendientes, a_revisar, aplicadas_solas = [], [], 0
    for doc in db.collection("cambios_temario_propuestos").stream():
        d = doc.to_dict() or {}
        if d.get("estado", "pendiente") == "pendiente":
            (a_revisar if d.get("requiere_revision") else pendientes).append(d)
        elif d.get("estado") == "aprobado" and d.get("automatico") and (d.get("fecha_revision") or "") >= hace_7d:
            aplicadas_solas += 1
    if a_revisar:
        accionables.append(f"{len(a_revisar)} cambio(s) de temario esperan tu decisión y están marcados «revisar con cuidado» (posible cruce entre leyes). Pégame el cambio y te digo si aprobarlo (panel → Vigilancia BOE).")
    if pendientes:
        accionables.append(f"{len(pendientes)} cambio(s) de temario pendientes de aprobar (panel → Vigilancia BOE → Cambios de temario).")
    datos.append(f"Cambios de temario aplicados solos esta semana: {aplicadas_solas}.")

    # --- Preguntas de IA que salen de artículos que han cambiado
    try:
        from banco_preguntas_ia import preguntas_a_revisar

        n_preguntas = len(preguntas_a_revisar(db, limite=0))
        if n_preguntas:
            accionables.append(f"{n_preguntas} pregunta(s) del banco de IA salen de artículos cuyo texto cambió. Dime «revisa las preguntas marcadas» y las miramos juntos (no se han desactivado: siguen saliendo en los tests hasta que se decida).")
    except Exception:
        logger.warning("No se pudo contar las preguntas a revisar", exc_info=True)

    # --- Avisos oficiales
    n_avisos = sum(1 for _ in db.collection("avisos_oficiales").where("estado", "==", "pendiente").stream())
    if n_avisos:
        accionables.append(f"{n_avisos} aviso(s) oficial(es) del BOE/INAP pendientes de publicar (panel → Vigilancia BOE → Avisos).")

    # --- Salud de la vigilancia del BOE
    salud = db.collection("config").document("vigilancia_boe_salud").get().to_dict() or {}
    if int(salud.get("dias_seguidos_con_problemas", 0) or 0) >= 2:
        accionables.append(f"La vigilancia del BOE lleva {salud['dias_seguidos_con_problemas']} días con problemas: {'; '.join((salud.get('problemas') or [])[:3])}.")
    estado_boe = db.collection("config").document("vigilancia_boe").get().to_dict() or {}
    reintentos = estado_boe.get("reintentos_no_procesado") or {}
    if reintentos:
        n = sum(len(v.get("bloques") or []) for v in reintentos.values())
        datos.append(f"Artículos del BOE que la IA no pudo procesar y se reintentan: {n}.")

    # --- Coherencia del temario
    try:
        _, hallazgos = informe_coherencia(_leer_temario(db))
        datos.append(f"Hallazgos de coherencia del temario: {hallazgos} (detalle en la rama temario-export, INFORME.md).")
        if hallazgos:
            accionables.append(f"El informe de coherencia del temario tiene {hallazgos} hallazgo(s): dime «revisa el temario» y los reviso contigo.")
    except Exception:
        logger.warning("No se pudo calcular el informe de coherencia", exc_info=True)

    # --- Gasto de IA
    gasto = db.collection("config").document("coste_ia_global").get().to_dict() or {}
    dias = gasto.get("dias") or {}
    corte = (datetime.utcnow() - timedelta(days=7)).strftime("%Y-%m-%d")
    ultimos = {d: v for d, v in dias.items() if d >= corte}
    total = sum(float((v or {}).get("coste", 0) or 0) for v in ultimos.values())
    maximo = max((float((v or {}).get("coste", 0) or 0) for v in ultimos.values()), default=0.0)
    datos.append(f"Gasto estimado en IA los últimos 7 días: {total:.2f} € (día más alto: {maximo:.2f} €; tope diario: {tope_diario_eur():.0f} €).")
    if any((v or {}).get("aviso_100") for v in ultimos.values()):
        accionables.append("Esta semana se alcanzó el tope diario de gasto en IA y las herramientas se pausaron. Mira si fue uso real o abuso (y sube IA_TOPE_GASTO_DIARIO_EUR en Render si fue legítimo).")

    # --- Stripe
    corregidas = _eventos_ultimos_7_dias(db, "stripe_corregidas")
    if corregidas:
        accionables.append(f"La reconciliación con Stripe corrigió {corregidas} suscripción(es) esta semana: algún webhook falló o se perdió.")

    # --- Suscriptores de avisos de convocatoria
    try:
        from suscriptores_avisos import resumen as resumen_avisos

        confirmados, nuevos_avisos = resumen_avisos(db)
        datos.append(f"Suscriptores de avisos de convocatoria: {confirmados} confirmados (+{nuevos_avisos} esta semana).")
    except Exception:
        logger.warning("No se pudo contar los suscriptores de avisos", exc_info=True)

    # --- Visitantes que prueban sin registrarse
    try:
        from pruebas_visitantes import resumen_semana

        datos.append(resumen_semana(db))
    except Exception:
        logger.warning("No se pudo leer el contador de pruebas sin registro", exc_info=True)

    # --- Usuarios nuevos
    try:
        nuevos = sum(1 for _ in db.collection("usuarios").where("fecha_creacion", ">=", hace_7d).stream())
        datos.append(f"Usuarios nuevos esta semana: {nuevos}.")
    except Exception:
        logger.warning("No se pudo contar los usuarios nuevos", exc_info=True)

    return accionables, datos
