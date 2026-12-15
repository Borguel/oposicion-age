"""Franjas de precio de la API de DeepSeek (módulo ligero, sin dependencias de la app).

DeepSeek cobra el DOBLE en "hora cara" (peak): de lunes a viernes, 01:00-04:00 y 06:00-10:00 UTC. El resto del día y
los sábados y domingos completos es "hora barata" (off-peak). Franjas anotadas el 16-08-2026 (ver coste_ia.py para los
precios); si DeepSeek las cambia, basta con la variable de entorno IA_HORAS_PICO_UTC (p. ej. "1-4,6-10") o con editar
HORAS_PICO_UTC, y repasar los tests.

Uso:
    python tarifa_deepseek.py                    # dice si ahora es barata o cara y cuándo vuelve la barata
    python tarifa_deepseek.py --exigir-barata    # sale con error (1) en hora cara; --forzar lo permite

Regla del proyecto (CLAUDE.md): todo trabajo por lotes con DeepSeek se lanza en hora barata.
"""
import os
import sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

HORAS_PICO_UTC = ((1, 4), (6, 10))  # [inicio, fin) en horas UTC, de lunes a viernes
ZONA_ESPANA = ZoneInfo("Europe/Madrid")


def _franjas():
    texto = os.getenv("IA_HORAS_PICO_UTC", "").strip()
    if not texto:
        return HORAS_PICO_UTC
    try:
        franjas = tuple(tuple(int(x) for x in trozo.split("-")) for trozo in texto.split(","))
        if all(len(f) == 2 and 0 <= f[0] < f[1] <= 24 for f in franjas):
            return franjas
    except ValueError:
        pass
    return HORAS_PICO_UTC


def _utc(ahora):
    if ahora is None:
        return datetime.now(timezone.utc)
    return ahora.replace(tzinfo=timezone.utc) if ahora.tzinfo is None else ahora.astimezone(timezone.utc)


def es_hora_cara(ahora=None):
    """True si `ahora` (datetime; naive = UTC) cae en una franja cara: lunes-viernes dentro de las franjas."""
    ahora = _utc(ahora)
    if ahora.weekday() >= 5:  # sábado y domingo: todo el día barato
        return False
    return any(ini <= ahora.hour < fin for ini, fin in _franjas())


def proxima_hora_barata(ahora=None):
    """Instante (UTC) en que empieza la siguiente franja barata; `ahora` si ya lo es."""
    ahora = _utc(ahora)
    cursor = ahora
    for _ in range(24 * 8):
        if not es_hora_cara(cursor):
            return cursor if cursor == ahora else cursor.replace(minute=0, second=0, microsecond=0)
        cursor = (cursor + timedelta(hours=1)).replace(minute=0, second=0, microsecond=0)
    return cursor


def estado_tarifa(ahora=None):
    ahora = _utc(ahora)
    local = ahora.astimezone(ZONA_ESPANA)
    if es_hora_cara(ahora):
        vuelve = proxima_hora_barata(ahora)
        return (f"CARA (el doble de precio). Ahora son las {ahora:%H:%M} UTC ({local:%H:%M} en España). "
                f"La hora barata empieza a las {vuelve:%H:%M} UTC ({vuelve.astimezone(ZONA_ESPANA):%H:%M} en España, "
                f"{vuelve:%d-%m-%Y}).")
    return (f"BARATA. Ahora son las {ahora:%H:%M} UTC ({local:%H:%M} en España). "
            "Lunes a viernes es cara de 01:00 a 04:00 y de 06:00 a 10:00 UTC; sábado y domingo, barata todo el día.")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    print(estado_tarifa())
    if "--exigir-barata" in argv and es_hora_cara() and "--forzar" not in argv:
        print("ERROR: es hora cara de DeepSeek. Espera a la hora barata o repite con forzar (solo si el dueño lo ha pedido).",
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
