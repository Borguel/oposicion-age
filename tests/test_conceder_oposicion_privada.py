"""conceder_oposicion_privada: solo oposiciones privadas, solo suscripciones.<op>, nunca escribe en vista previa."""
import pytest

import conceder_oposicion_privada as c


def _usuarios(db):
    db.sembrar(("usuarios", "u1"), {"email": "a@x.com", "suscripciones": {"AGE": {"plan": "gratis"}}, "otro": "intacto"})
    db.sembrar(("usuarios", "u2"), {"email": "b@x.com"})


def _buscar(email):
    return {"a@x.com": "u1", "b@x.com": "u2"}.get(email)


def test_vista_previa_no_escribe_nada(db):
    _usuarios(db)
    res = c.conceder(db, _buscar, "AUXILIAR_ROZAS", ["a@x.com", "b@x.com"], aplicar=False)
    assert [r for _c, r in res] == ["se concedería (vista previa)"] * 2
    assert "AUXILIAR_ROZAS" not in (db.leer(("usuarios", "u1")).get("suscripciones") or {})


def test_aplicar_escribe_solo_esa_oposicion_y_es_idempotente(db):
    _usuarios(db)
    c.conceder(db, _buscar, "AUXILIAR_ROZAS", ["A@x.com"], aplicar=True)
    u = db.leer(("usuarios", "u1"))
    sub = u["suscripciones"]["AUXILIAR_ROZAS"]
    assert sub["plan"] == "premium" and sub["subscription_status"] == "active" and sub["concedido_por_admin"]["motivo"]
    assert u["suscripciones"]["AGE"] == {"plan": "gratis"} and u["otro"] == "intacto"  # nada más cambia
    assert db.leer(("usuarios", "u2")).get("suscripciones") is None
    assert [r for _c, r in c.conceder(db, _buscar, "AUXILIAR_ROZAS", ["a@x.com"], aplicar=True)] == ["ya tenía el acceso concedido"]


def test_cuenta_inexistente_se_avisa_sin_romper_y_el_correo_sale_enmascarado(db):
    _usuarios(db)
    res = c.conceder(db, _buscar, "AUXILIAR_ROZAS", ["nadie@x.com"], aplicar=True)
    assert res[0][0] == "na***@x.com" and "NO ENCONTRADA" in res[0][1]


def test_solo_acepta_oposiciones_privadas(db):
    _usuarios(db)
    for publica in ("AGE", "GACE", "AUXILIAR", "AUXILIO_JUDICIAL", "NO_EXISTE"):
        with pytest.raises(ValueError):
            c.conceder(db, _buscar, publica, ["a@x.com"], aplicar=True)
    assert "AGE" in db.leer(("usuarios", "u1"))["suscripciones"]
