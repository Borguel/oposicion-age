from datetime import datetime, timedelta

import analisis_embudo as a

AHORA = datetime(2026, 12, 19, 12, 0, 0)


def _u(creado_dias=10, verificado=True, desechable=False, subs=None, tests=()):
    creado = AHORA - timedelta(days=creado_dias)
    lista = [{"fecha": (creado + timedelta(hours=h)).isoformat(), "tipo": tipo, "estado": "finalizado"} for h, tipo in tests]
    return a.resumir_usuario({"creado": creado, "verificado": verificado, "desechable": desechable},
                             {"suscripciones": subs or {}}, lista, AHORA)


def test_resumen_de_un_usuario_activo():
    r = _u(subs={"GACE": {"plan": "gratis", "prueba_fin": "2027-01-01T00:00:00"}},
           tests=[(1, "oficial"), (30, "personalizado"), (24 * 8, "oficial")])
    assert r["n_tests"] == 3 and r["dias_con_test"] == 3 and r["volvio_tras_7_dias"] is True
    assert r["activada"] and r["prueba_arrancada"] and not r["de_pago"]
    assert 0.9 < r["horas_hasta_primer_test"] < 1.1 and r["tipo_primer_test"] == "oficial"


def test_usuario_sin_tests_ni_oposicion():
    r = _u(verificado=False)
    assert r["n_tests"] == 0 and r["dias_sin_actividad"] is None and r["horas_hasta_primer_test"] is None


def test_de_pago_exige_plan_y_suscripcion_de_stripe():
    assert _u(subs={"AGE": {"plan": "premium", "stripe_subscription_id": "sub_1"}})["de_pago"] is True
    assert _u(subs={"AGE": {"plan": "premium"}})["de_pago"] is False


def test_informe_cuenta_embudo_y_causas_sin_datos_personales():
    resumenes = [
        _u(verificado=False),
        _u(desechable=True),
        _u(),  # verificado, sin oposición
        _u(subs={"AGE": {"plan": "gratis", "prueba_fin": None}}),
        _u(subs={"AGE": {"plan": "gratis", "prueba_fin": "2027-01-01"}}, tests=[(1, "oficial")]),
        _u(creado_dias=20, subs={"GACE": {"plan": "gratis", "prueba_fin": "2027-01-01"}},
           tests=[(1, "oficial"), (2, "personalizado"), (24 * 9, "oficial")]),
    ]
    texto = "\n".join(a.construir_informe(resumenes))
    assert "Registrados: 6 (100 %)" in texto
    assert "Con ≥1 test terminado: 2" in texto
    assert "no ha verificado el correo: 1" in texto and "correo desechable" in texto
    assert "no ha elegido/activado ninguna oposición: 1" in texto
    assert "prueba sin arrancar: 1" in texto
    assert "HICIERON 1-2 TESTS: 1" in texto
    assert "@" not in texto  # nada de emails


def test_informe_sin_usuarios():
    assert a.construir_informe([]) == ["Sin usuarios en la ventana indicada."]
