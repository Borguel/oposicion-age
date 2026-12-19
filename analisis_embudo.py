"""Embudo de activación y retención (SOLO LECTURA, sin datos personales en la salida).

Responde a «¿en qué paso se pierde la gente entre registrarse y volver a usar la web?». Imprime únicamente
recuentos y porcentajes: nunca emails, nombres ni uids.

USO: python analisis_embudo.py [DIAS_VENTANA]   (por defecto, usuarios registrados en los últimos 90 días)
Variables de entorno: FIREBASE_CREDENTIALS_JSON (o FIREBASE_KEY_PATH)."""
import json
import os
import sys
from collections import Counter
from datetime import datetime, timedelta

PLANES_DE_PAGO = ("basico", "premium")


def _fecha(valor):
    """Fecha ISO (con o sin Z) -> datetime ingenuo UTC; None si no se puede interpretar."""
    if not valor:
        return None
    try:
        return datetime.fromisoformat(str(valor).replace("Z", "+00:00")).replace(tzinfo=None)
    except ValueError:
        return None


def resumir_usuario(auth_info, datos, tests, ahora):
    """Resumen anónimo de un usuario. `auth_info`: dict con creado (datetime), verificado, desechable, admin.
    `datos`: documento de Firestore. `tests`: lista de dicts con fecha (ISO), tipo, estado, oposicion."""
    subs = (datos or {}).get("suscripciones") or {}
    finalizados = sorted(
        (f, t) for t in tests if t.get("estado", "finalizado") == "finalizado" and (f := _fecha(t.get("fecha"))))
    primer_test = finalizados[0][0] if finalizados else None
    ultima = finalizados[-1][0] if finalizados else None
    creado = auth_info["creado"]
    return {
        "creado": creado,
        "verificado": bool(auth_info.get("verificado")),
        "desechable": bool(auth_info.get("desechable")),
        "activada": bool(subs),
        "prueba_arrancada": any((s or {}).get("prueba_fin") for s in subs.values()),
        "de_pago": any((s or {}).get("plan") in PLANES_DE_PAGO and (s or {}).get("stripe_subscription_id")
                       for s in subs.values()),
        "oposiciones": sorted(subs),
        "n_tests": len(finalizados),
        "dias_con_test": len({f.date() for f, _ in finalizados}),
        "horas_hasta_primer_test": ((primer_test - creado).total_seconds() / 3600) if primer_test else None,
        "volvio_tras_7_dias": bool(primer_test and any((f - creado).days >= 7 for f, _ in finalizados)),
        "dias_sin_actividad": (ahora - ultima).days if ultima else None,
        "tipo_primer_test": finalizados[0][1].get("tipo") if finalizados else None,
    }


def _pct(parte, total):
    return f"{(100 * parte / total):.0f} %" if total else "—"


def construir_informe(resumenes):
    """Lista de líneas de texto con el embudo y su lectura a partir de los resúmenes anónimos."""
    n = len(resumenes)
    if not n:
        return ["Sin usuarios en la ventana indicada."]
    pasos = [
        ("Registrados", lambda r: True),
        ("Con el correo verificado", lambda r: r["verificado"]),
        ("Con una oposición activada", lambda r: r["activada"]),
        ("Con la prueba gratuita arrancada", lambda r: r["prueba_arrancada"]),
        ("Con ≥1 test terminado", lambda r: r["n_tests"] >= 1),
        ("Con ≥2 tests terminados", lambda r: r["n_tests"] >= 2),
        ("Con tests en ≥2 días distintos", lambda r: r["dias_con_test"] >= 2),
        ("Con actividad a partir de los 7 días del registro", lambda r: r["volvio_tras_7_dias"]),
        ("De pago", lambda r: r["de_pago"]),
    ]
    lineas = ["EMBUDO (usuarios registrados en la ventana, sin administradores):"]
    for nombre, cond in pasos:
        c = sum(1 for r in resumenes if cond(r))
        lineas.append(f"  {nombre}: {c} ({_pct(c, n)})")

    sin_test = [r for r in resumenes if r["n_tests"] == 0]
    lineas.append(f"\nQUIÉNES NO HAN HECHO NINGÚN TEST: {len(sin_test)} ({_pct(len(sin_test), n)})")
    causas = Counter()
    for r in sin_test:
        if not r["verificado"]:
            causas["no ha verificado el correo"] += 1
        elif r["desechable"]:
            causas["correo desechable (no se concede la prueba)"] += 1
        elif not r["activada"]:
            causas["verificado pero no ha elegido/activado ninguna oposición"] += 1
        elif not r["prueba_arrancada"]:
            causas["oposición activada pero prueba sin arrancar"] += 1
        else:
            causas["tiene prueba activa pero no ha hecho ningún test"] += 1
    for causa, c in causas.most_common():
        lineas.append(f"  {causa}: {c} ({_pct(c, len(sin_test))})")

    pocos = [r for r in resumenes if 1 <= r["n_tests"] <= 2]
    lineas.append(f"\nHICIERON 1-2 TESTS: {len(pocos)} ({_pct(len(pocos), n)}). De ellos:")
    if pocos:
        sin_volver = [r for r in pocos if (r["dias_sin_actividad"] or 0) >= 3]
        lineas.append(f"  llevan ≥3 días sin hacer otro test: {len(sin_volver)} ({_pct(len(sin_volver), len(pocos))})")
        tramos = Counter()
        for r in pocos:
            d = r["dias_sin_actividad"] or 0
            tramos["0-1 días" if d <= 1 else "2-3 días" if d <= 3 else "4-7 días" if d <= 7 else "más de 7 días"] += 1
        lineas.append("  tiempo desde su último test: " + ", ".join(f"{k}: {v}" for k, v in sorted(tramos.items())))
        lineas.append("  tipo de su primer test: " + ", ".join(
            f"{k or 'sin dato'}: {v}" for k, v in Counter(r["tipo_primer_test"] for r in pocos).most_common()))
        lineas.append("  hicieron todos sus tests el mismo día del registro: "
                      f"{sum(1 for r in pocos if r['dias_con_test'] == 1 and (r['horas_hasta_primer_test'] or 99) < 24)}")
        con_prueba = sum(1 for r in sin_volver if r["prueba_arrancada"])
        lineas.append(f"  de los que no vuelven, con la prueba de 7 días arrancada: {con_prueba}")

    horas = sorted(r["horas_hasta_primer_test"] for r in resumenes if r["horas_hasta_primer_test"] is not None)
    if horas:
        lineas.append(f"\nTIEMPO ENTRE REGISTRO Y PRIMER TEST: mediana {horas[len(horas) // 2]:.1f} h; "
                      f"el {_pct(sum(1 for h in horas if h < 1), len(horas))} lo hace en la primera hora.")
    por_op = Counter(op for r in resumenes for op in r["oposiciones"])
    if por_op:
        lineas.append("OPOSICIONES ACTIVADAS: " + ", ".join(f"{k}: {v}" for k, v in por_op.most_common()))
    return lineas


def _conectar():
    import firebase_admin
    from firebase_admin import credentials, firestore
    if not firebase_admin._apps:
        cred_json = os.getenv("FIREBASE_CREDENTIALS_JSON")
        cred = credentials.Certificate(json.loads(cred_json) if cred_json
                                       else os.getenv("FIREBASE_KEY_PATH", "clave-firebase.json"))
        firebase_admin.initialize_app(cred)
    return firestore.client()


def main(dias=90):
    from firebase_admin import auth as firebase_auth

    from registro_progreso_usuario import es_dominio_email_desechable
    db = _conectar()
    ahora = datetime.utcnow()
    desde = ahora - timedelta(days=dias)
    resumenes = []
    for u in firebase_auth.list_users().iterate_all():
        creado = datetime.utcfromtimestamp(u.user_metadata.creation_timestamp / 1000)
        if creado < desde or (u.custom_claims or {}).get("admin") or u.disabled:
            continue
        ref = db.collection("usuarios").document(u.uid)
        datos = ref.get().to_dict() or {}
        tests = [d.to_dict() or {} for d in ref.collection("tests").select(["fecha", "tipo", "estado"]).stream()]
        resumenes.append(resumir_usuario(
            {"creado": creado, "verificado": u.email_verified,
             "desechable": es_dominio_email_desechable(u.email or "")}, datos, tests, ahora))
    print(f"Ventana: últimos {dias} días. Usuarios analizados: {len(resumenes)} (sin administradores ni bloqueados).")
    print("\n".join(construir_informe(resumenes)))
    return 0


if __name__ == "__main__":
    sys.exit(main(int(sys.argv[1]) if len(sys.argv) > 1 else 90))
