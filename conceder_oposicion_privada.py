"""Concede acceso PERMANENTE a una oposición PRIVADA (oculta: Metro, Las Rozas...) a cuentas ya registradas.

Hace lo mismo que el panel admin (Usuarios -> Planes del cliente -> plan Premium) pero por lotes y sin abrir el panel: escribe SOLO en
`usuarios/<uid>.suscripciones.<OPOSICION>` (plan, estado y quién lo concedió). No toca Stripe, ni otras oposiciones, ni el resto de la cuenta.
Solo admite oposiciones marcadas `oculta` en oposiciones.py (las públicas se contratan o se activan con su prueba).

USO:
  python conceder_oposicion_privada.py AUXILIAR_ROZAS correo1@x.com,correo2@x.com            # vista previa: no escribe nada
  python conceder_oposicion_privada.py AUXILIAR_ROZAS correo1@x.com,correo2@x.com --aplicar  # concede de verdad

Variables de entorno: FIREBASE_KEY_PATH (o FIREBASE_CREDENTIALS_JSON).
"""
import argparse
import sys
from datetime import datetime

from oposiciones import OPOSICIONES


def _enmascarar(email):
    usuario, _, dominio = email.partition("@")
    return f"{usuario[:2]}***@{dominio}"


def conceder(db, buscar_uid, oposicion, emails, aplicar=False, motivo="Oposición privada: preparación personal", ahora=None):
    """Devuelve [(email_enmascarado, resultado)]. `buscar_uid(email) -> uid | None` (Firebase Auth)."""
    datos_op = OPOSICIONES.get(oposicion)
    if not datos_op or not datos_op.get("oculta"):
        raise ValueError(f"{oposicion!r} no es una oposición privada (oculta): este script solo concede acceso a las privadas.")
    ahora = (ahora or datetime.utcnow()).isoformat()
    resultados = []
    for email in sorted({e.strip().lower() for e in emails if e.strip()}):
        uid = buscar_uid(email)
        if not uid:
            resultados.append((_enmascarar(email), "NO ENCONTRADA en Firebase Auth (¿está registrada con ese correo?)"))
            continue
        ref = db.collection("usuarios").document(uid)
        if not ref.get().exists:
            resultados.append((_enmascarar(email), "sin ficha en Firestore (que entre una vez en la web y repetir)"))
            continue
        actual = ((ref.get().to_dict() or {}).get("suscripciones") or {}).get(oposicion) or {}
        if actual.get("plan") == "premium" and actual.get("subscription_status") == "active":
            resultados.append((_enmascarar(email), "ya tenía el acceso concedido"))
            continue
        if aplicar:
            ref.update({
                f"suscripciones.{oposicion}.plan": "premium",
                f"suscripciones.{oposicion}.subscription_status": "active",
                f"suscripciones.{oposicion}.plan_updated_at": ahora,
                f"suscripciones.{oposicion}.concedido_por_admin": {"por": "script", "email_admin": "conceder_oposicion_privada", "fecha": ahora, "motivo": motivo},
            })
        resultados.append((_enmascarar(email), "acceso CONCEDIDO" if aplicar else "se concedería (vista previa)"))
    return resultados


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("oposicion")
    ap.add_argument("emails", help="correos separados por comas")
    ap.add_argument("--aplicar", action="store_true")
    args = ap.parse_args(argv)
    from diagnosticar_usuario import conectar_firestore
    from firebase_admin import auth as firebase_auth

    db = conectar_firestore()

    def buscar_uid(email):
        try:
            return firebase_auth.get_user_by_email(email).uid
        except firebase_auth.UserNotFoundError:
            return None

    try:
        resultados = conceder(db, buscar_uid, args.oposicion, args.emails.split(","), aplicar=args.aplicar)
    except ValueError as exc:
        print(f"❌ {exc}")
        return 1
    for correo, resultado in resultados:
        print(f"  {correo}: {resultado}")
    if not args.aplicar:
        print("Vista previa: no se ha escrito nada. Repite con --aplicar para conceder el acceso.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
