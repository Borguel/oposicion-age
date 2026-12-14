import json
from pathlib import Path

import aplicar_explicaciones_manuales as a

CARPETA = Path(a.CARPETA)


def _buena():
    return ("A) Es incorrecta porque el artículo citado no recoge ese plazo. "
            "B) Es correcta porque coincide con la norma. "
            "C) Es incorrecta porque confunde dos supuestos distintos del procedimiento. "
            "D) Es incorrecta porque la ley no prevé esa excepción en ningún caso.")


def test_explicacion_valida():
    assert a.validar_explicacion(_buena()) == []


def test_explicacion_sin_una_opcion_o_corta():
    assert "falta D)" in a.validar_explicacion(_buena().replace("D)", "E)"))
    assert a.validar_explicacion("A) B) C) D)") == ["demasiado corta"]
    assert a.validar_explicacion(None) == ["demasiado corta"]


def test_ficheros_manuales_del_repo_son_validos():
    for cuerpo in a.CUERPOS:
        expl, rev = a.cargar_fichero(cuerpo)
        assert not (set(expl) & set(rev)), cuerpo
        for i, t in expl.items():
            assert a.validar_explicacion(t) == [], (cuerpo, i)
        json.dumps(rev)
