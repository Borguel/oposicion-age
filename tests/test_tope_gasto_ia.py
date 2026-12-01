"""Tope global de gasto diario en IA (tope_gasto_ia.py): suma de todos los
usuarios, aviso al 80 % y al 100 % (una vez al día cada uno) y corte suave de
las herramientas que usan IA."""
from datetime import datetime
from unittest.mock import patch

import pytest

import limites_uso
import tope_gasto_ia
from coste_ia import coste_estimado


@pytest.fixture(autouse=True)
def _limpiar_cache(monkeypatch):
    monkeypatch.setenv("IA_TOPE_GASTO_DIARIO_EUR", "10")
    tope_gasto_ia.invalidar_cache()
    yield
    tope_gasto_ia.invalidar_cache()


def _hoy():
    return datetime.utcnow().strftime("%Y-%m-%d")


def _tokens_para(euros):
    # tokens de salida que cuestan ~`euros` según la tarifa estimada
    unidad = coste_estimado(0, 1_000_000)
    return int(1_000_000 * euros / unidad)


def test_suma_el_gasto_de_todos_los_usuarios_en_el_contador_del_dia(db):
    tope_gasto_ia.registrar_gasto_global(db, 1000, 2000, 1)
    tope_gasto_ia.registrar_gasto_global(db, 500, 500, 2)

    dia = db.leer(("config", "coste_ia_global"))["dias"][_hoy()]
    assert dia["tokens_in"] == 1500 and dia["tokens_out"] == 2500 and dia["llamadas"] == 3
    assert dia["coste"] == pytest.approx(coste_estimado(1500, 2500))


def test_avisa_al_80_y_al_100_por_ciento_una_sola_vez_cada_uno(db):
    with patch("email_utils.enviar_email_alerta_tope_ia") as mock_email:
        tope_gasto_ia.registrar_gasto_global(db, 0, _tokens_para(8.5))   # 85 % -> aviso 80
        tope_gasto_ia.registrar_gasto_global(db, 0, _tokens_para(0.2))   # 87 % -> nada nuevo
        tope_gasto_ia.registrar_gasto_global(db, 0, _tokens_para(2.0))   # >100 % -> aviso 100
        tope_gasto_ia.registrar_gasto_global(db, 0, _tokens_para(1.0))   # nada nuevo

    assert [c.kwargs["superado"] for c in mock_email.call_args_list] == [False, True]


def test_superado_el_tope_las_herramientas_de_ia_se_cortan_pero_no_las_que_no_usan_ia(db):
    db.sembrar(("usuarios", "u1"), {"email": "u@x.com"})
    with patch("email_utils.enviar_email_alerta_tope_ia"):
        tope_gasto_ia.registrar_gasto_global(db, 0, _tokens_para(11))

    ok_ia, mensaje, _, _ = limites_uso.reservar_uso(db, "u1", "chat_temario", "premium")
    ok_oficial, _, _, _ = limites_uso.reservar_uso(db, "u1", "test_oficial", "premium")
    ok_verif, _, _, _ = limites_uso.verificar_limite_uso(db, "u1", "premium", "pdf_ia")
    ok_multi, msg_multi = limites_uso.reservar_uso_multiple(
        db, "u1", ("test_avanzado_verificado", "test_avanzado_verificado_mensual"), "premium", 5)

    assert ok_ia is False and mensaje == tope_gasto_ia.MENSAJE_TOPE
    assert ok_oficial is True  # no llama a ninguna IA
    assert ok_verif is False
    assert ok_multi is False and msg_multi == tope_gasto_ia.MENSAJE_TOPE


def test_con_el_tope_a_cero_esta_desactivado(db, monkeypatch):
    monkeypatch.setenv("IA_TOPE_GASTO_DIARIO_EUR", "0")
    with patch("email_utils.enviar_email_alerta_tope_ia") as mock_email:
        tope_gasto_ia.registrar_gasto_global(db, 0, _tokens_para(500))
    assert tope_gasto_ia.tope_superado(db) is False
    mock_email.assert_not_called()


def test_si_falla_la_lectura_no_se_bloquea_a_nadie(db):
    with patch.object(tope_gasto_ia, "coste_global_hoy", side_effect=RuntimeError("firestore caído")):
        assert tope_gasto_ia.tope_superado(db) is False


def test_el_gasto_de_un_usuario_tambien_alimenta_el_contador_global(db):
    import coste_ia
    db.sembrar(("usuarios", "u1"), {"email": "u@x.com"})
    coste_ia.guardar_coste_directo(db, "u1", 100, 200, 1)

    assert db.leer(("config", "coste_ia_global"))["dias"][_hoy()]["tokens_out"] == 200
