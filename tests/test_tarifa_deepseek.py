"""Franjas cara/barata de DeepSeek (tarifa_deepseek.py)."""
from datetime import datetime, timezone

import pytest

import tarifa_deepseek as t


def utc(dia, hora, minuto=0):
    # 2026-12-14 es lunes
    return datetime(2026, 12, dia, hora, minuto, tzinfo=timezone.utc)


@pytest.mark.parametrize("hora,cara", [(0, False), (1, True), (3, True), (4, False), (5, False), (6, True), (9, True),
                                       (10, False), (21, False), (23, False)])
def test_franjas_de_lunes_a_viernes(hora, cara):
    for dia in (14, 15, 16, 17, 18):  # lunes a viernes
        assert t.es_hora_cara(utc(dia, hora)) is cara


def test_fin_de_semana_siempre_barato():
    for dia in (19, 20):  # sábado y domingo
        for hora in range(24):
            assert t.es_hora_cara(utc(dia, hora)) is False


def test_proxima_hora_barata():
    assert t.proxima_hora_barata(utc(15, 7, 30)) == utc(15, 10)
    assert t.proxima_hora_barata(utc(15, 2)) == utc(15, 4)
    assert t.proxima_hora_barata(utc(15, 21, 30)) == utc(15, 21, 30)  # ya es barata


def test_estado_en_hora_espanola_invierno_y_verano():
    assert "08:30 en España" in t.estado_tarifa(utc(15, 7, 30))  # CET = UTC+1
    verano = datetime(2026, 7, 14, 7, 30, tzinfo=timezone.utc)  # martes
    assert "09:30 en España" in t.estado_tarifa(verano)  # CEST = UTC+2
    assert t.estado_tarifa(utc(15, 7, 30)).startswith("CARA")
    assert t.estado_tarifa(utc(15, 21)).startswith("BARATA")


def test_datetime_sin_zona_se_toma_como_utc():
    assert t.es_hora_cara(datetime(2026, 12, 15, 7, 0)) is True


def test_franjas_configurables_por_entorno(monkeypatch):
    monkeypatch.setenv("IA_HORAS_PICO_UTC", "12-14")
    assert t.es_hora_cara(utc(15, 13)) is True
    assert t.es_hora_cara(utc(15, 7)) is False
    monkeypatch.setenv("IA_HORAS_PICO_UTC", "basura")
    assert t.es_hora_cara(utc(15, 7)) is True  # valor inválido: se usan las franjas por defecto


def test_el_script_falla_en_hora_cara_salvo_forzar(monkeypatch, capsys):
    monkeypatch.setattr(t, "es_hora_cara", lambda ahora=None: True)
    assert t.main(["--exigir-barata"]) == 1
    assert t.main(["--exigir-barata", "--forzar"]) == 0
    monkeypatch.setattr(t, "es_hora_cara", lambda ahora=None: False)
    assert t.main(["--exigir-barata"]) == 0



def test_todos_los_workflows_con_deepseek_comprueban_la_hora_barata():
    import glob
    import os
    raiz = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".github", "workflows")
    sin_guardia = []
    for f in sorted(glob.glob(os.path.join(raiz, "*.yml"))):
        texto = open(f, encoding="utf-8").read()
        if "DEEPSEEK_API_KEY" in texto and "tarifa_deepseek.py --exigir-barata" not in texto:
            sin_guardia.append(os.path.basename(f))
    assert not sin_guardia, sin_guardia


def test_la_vigilancia_del_boe_corre_en_hora_barata():
    import os
    import re
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    texto = open(os.path.join(raiz, ".github", "workflows", "vigilar-boe.yml"), encoding="utf-8").read()
    minuto, hora = re.search(r'cron: "(\d+) (\d+) ', texto).groups()
    assert not t.es_hora_cara(utc(15, int(hora), int(minuto)))
