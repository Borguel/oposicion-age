"""Decisiones sobre las preguntas de Justicia en «A revisar»: formato, seguridad y coherencia con los datos extraídos."""
import json
from pathlib import Path

import pytest

import aplicar_revision_a_revisar as a

CARPETA = Path(__file__).resolve().parent.parent / "datos_examenes" / "justicia"
CUERPOS = ("gestion", "auxilio", "tramitacion")
ESPERADO = {"gestion": 27, "auxilio": 38, "tramitacion": 3}


@pytest.mark.parametrize("cuerpo", CUERPOS)
def test_todas_las_decisiones_son_validas(cuerpo):
    decisiones = a.cargar_fichero(cuerpo)
    assert len(decisiones) == ESPERADO[cuerpo]
    problemas = [p for i, d in decisiones.items() for p in a.validar_decision(i, d)]
    assert problemas == []


def test_ningun_enunciado_se_reescribe_y_los_cambios_son_los_previstos():
    # Solo se tocan la opción B de Gestión (Plan Estatal) y la B de Auxilio (artefacto «3 »), y las dos respuestas/claves revisadas.
    con_opciones = {c: [i for i, d in a.cargar_fichero(c).items() if d.get("opciones")] for c in CUERPOS}
    assert len(con_opciones["gestion"]) == 1 and len(con_opciones["auxilio"]) == 1 and not con_opciones["tramitacion"]
    cambian_clave = [i for c in CUERPOS for i, d in a.cargar_fichero(c).items()
                     if "respuesta_correcta" in d and d["respuesta_correcta"] != d["respuesta_original"]]
    assert len(cambian_clave) == 1


def test_los_ids_son_del_cuerpo_que_toca():
    prefijo = {"gestion": "ges_", "auxilio": "aux_", "tramitacion": "tra_"}
    for c in CUERPOS:
        assert all(i.startswith(prefijo[c]) for i in a.cargar_fichero(c))


def test_validaciones_rechazan_lo_inseguro():
    base = {"accion": "publicar", "nota": "ok", "pregunta_inicio": "x", "respuesta_original": "A",
            "explicacion": "A) uno. " * 20 + "B) dos. C) tres. D) cuatro."}
    assert a.validar_decision("id", base) == []
    assert a.validar_decision("id", {**base, "accion": "borrar"})
    assert a.validar_decision("id", {**base, "nota": ""})
    assert a.validar_decision("id", {**base, "explicacion": "corta"})
    assert a.validar_decision("id", {**base, "respuesta_original": "Z"})
    assert a.validar_decision("id", {"accion": "descartar", "nota": "m", "pregunta_inicio": "x", "respuesta_original": "A", "explicacion": "A) B) C) D)" * 30})


def test_cambios_de_cada_accion_nunca_borran():
    actual = {"respuesta_correcta": "C", "opciones": {"A": "a", "B": "b", "C": "c", "D": "d"}}
    pub = {"accion": "publicar", "nota": "n", "explicacion": "A) a. " * 30 + "B) b. C) c. D) d.", "respuesta_correcta": "A",
           "opciones": {"B": "nuevo"}}
    c = a.cambios_de(pub, actual)
    assert c["activa"] is True and c["estado_revision"] == "aprobada"
    assert c["respuesta_correcta"] == "A" and c["respuesta_original"] == "C"
    assert c["opciones"]["B"] == "nuevo" and c["opciones"]["A"] == "a" and c["opciones_originales"] == {"B": "b"}
    assert a.cambios_de({"accion": "descartar", "nota": "n"}, actual) == {"activa": False, "estado_revision": "descartada", "motivo_revision": "n"}
    assert a.cambios_de({"accion": "mantener", "nota": "n"}, actual) == {"motivo_revision": "n"}
    assert "delete" not in str(c).lower()
