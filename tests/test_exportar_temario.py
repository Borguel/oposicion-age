"""Copia diaria del temario (exportar_temario.py + escribir_export_temario.py):
estructura de ficheros, informe de coherencia, pendientes y el endpoint."""
import os
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

import pytest

import escribir_export_temario
import exportar_temario
from oposiciones import coleccion_temario

_TEXTO_LARGO = "Artículo 14. Período de prueba. " + "Texto de la ley que ocupa bastante para no ser una ficha corta. " * 6


def _sembrar_tema(db, op, bloque, tema, fichas, titulo_tema="Tema de prueba", publicado=True):
    col = coleccion_temario(op)
    db.sembrar((col, bloque), {"titulo": f"Bloque {bloque}"})
    db.sembrar((col, bloque, "temas", tema), {"titulo": titulo_tema, "publicado": publicado})
    for ficha_id, titulo, texto in fichas:
        db.sembrar((col, bloque, "temas", tema, "subbloques", ficha_id),
                   {"titulo": titulo, "texto": texto, "fuente": "BOE", "fecha_ingesta": "2026-01-01T00:00:00"})


def test_genera_un_fichero_por_tema_con_sus_fichas_y_un_indice(db):
    _sembrar_tema(db, "GACE", "bloque_05", "tema_07", [("c1", "Estatuto de los Trabajadores", _TEXTO_LARGO)])

    r = exportar_temario.generar_export(db)

    md = r["archivos"]["GACE/bloque_05/tema_07.md"]
    assert "## Ficha `c1` — Estatuto de los Trabajadores" in md
    assert _TEXTO_LARGO.strip() in md
    assert "hash:" in md
    assert "GACE/bloque_05/tema_07.md" in r["archivos"]["INDICE.md"]
    assert r["resumen"]["temas"] == 1 and r["resumen"]["fichas"] == 1


def test_el_informe_detecta_vacios_duplicados_derogados_y_fichas_sin_titulo(db):
    _sembrar_tema(db, "AGE", "bloque_01", "tema_01", [], titulo_tema="Tema vacío")
    _sembrar_tema(db, "AGE", "bloque_01", "tema_02", [
        ("a", "", _TEXTO_LARGO),                                    # sin título
        ("b", "Norma X", _TEXTO_LARGO),                             # duplicado de "a"
        ("c", "Norma Y", "Artículo 9. (Derogado) " + "x" * 200),    # derogado
        ("d", "Norma Z", "corto"),                                  # muy corta
    ])

    informe = exportar_temario.generar_export(db)["archivos"]["INFORME.md"]

    assert "Temas sin fichas (1)" in informe and "AGE/bloque_01/tema_01" in informe
    assert "Fichas sin título (1)" in informe
    assert "Texto duplicado en varias fichas de la misma oposición (1)" in informe
    assert "1 fichas mencionan artículos «derogados»" in informe  # solo informativo
    assert "Fichas con artículos «derogados»" not in informe.split("## Solo informativo")[0]
    assert "Fichas muy cortas" in informe and "ficha `d`" in informe


def test_el_informe_avisa_si_el_tema_asignado_a_una_ley_no_contiene_esa_ley(db):
    # El caso real de la Ley 1/2005: su tema contiene en realidad la Ley 42/2007.
    _sembrar_tema(db, "GACE", "bloque_03", "tema_03", [("c1", "Ley 42/2007, del Patrimonio Natural y de la Biodiversidad", _TEXTO_LARGO)])
    leyes = {"BOE-A-2005-3941": {"nombre": "Ley 1/2005, derechos de emisión de gases de efecto invernadero",
                                 "bloque_tema": [("GACE", "bloque_03", "tema_03")]}}

    with patch.object(exportar_temario, "LEYES_VIGILADAS", leyes):
        informe = exportar_temario.generar_export(db)["archivos"]["INFORME.md"]

    assert "ninguna ficha parece ser de esta ley" in informe
    assert "Ley 42/2007" in informe


def test_el_informe_no_alerta_si_el_tema_si_contiene_la_ley(db):
    _sembrar_tema(db, "GACE", "bloque_05", "tema_07", [("c1", "RDL 2/2015 Estatuto de los Trabajadores", _TEXTO_LARGO)])
    leyes = {"BOE-A-2015-11430": {"nombre": "Real Decreto Legislativo 2/2015, texto refundido de la Ley del Estatuto de los Trabajadores",
                                  "bloque_tema": [("GACE", "bloque_05", "tema_07")]}}

    with patch.object(exportar_temario, "LEYES_VIGILADAS", leyes):
        informe = exportar_temario.generar_export(db)["archivos"]["INFORME.md"]

    assert "Ley vigilada ↔ contenido real del tema (0)" in informe


def test_pendientes_lista_propuestas_pendientes_y_aplicadas_solas_y_avisos(db):
    ahora = datetime.utcnow().isoformat()
    db.sembrar(("cambios_temario_propuestos", "p1"), {
        "estado": "pendiente", "ley_nombre": "Ley X", "articulo": "Artículo 5. Algo", "oposicion": "GACE",
        "bloque_id": "bloque_01", "tema_id": "tema_01", "subbloque_id": "c1", "resumen": "Cambia el plazo",
        "texto_eliminar": "quince días", "texto_anadir": "veinte días", "texto_vigente_boe": "Artículo 5 oficial",
        "requiere_revision": True, "motivo_revision": "posible cruce", "fecha_deteccion": ahora,
    })
    db.sembrar(("cambios_temario_propuestos", "p2"), {
        "estado": "aprobado", "automatico": True, "fecha_revision": ahora, "fecha_deteccion": ahora,
        "ley_nombre": "Ley Y", "texto_eliminar": "a", "texto_anadir": "b",
    })
    db.sembrar(("cambios_temario_propuestos", "p3"), {"estado": "descartado", "ley_nombre": "Ley Z", "fecha_deteccion": ahora})
    db.sembrar(("avisos_oficiales", "a1"), {"estado": "pendiente", "titulo": "Convocatoria nueva", "oposiciones": ["AGE"],
                                          "tipo": "convocatoria", "url_boe": "https://boe.es/x", "fecha_deteccion": ahora})

    r = exportar_temario.generar_export(db)
    md = r["archivos"]["PENDIENTES.md"]

    assert "[PENDIENTE · ⚠️ REVISAR CON CUIDADO] Ley X" in md
    assert "quince días" in md and "veinte días" in md and "Artículo 5 oficial" in md and "posible cruce" in md
    assert "[APLICADO SOLO] Ley Y" in md
    assert "Ley Z" not in md  # los descartados no aparecen
    assert "Convocatoria nueva" in md
    assert r["resumen"]["propuestas"] == 2 and r["resumen"]["avisos_pendientes"] == 1


def test_el_endpoint_exige_la_clave_de_cron_y_devuelve_el_export(client, db):
    _sembrar_tema(db, "AUXILIAR", "bloque_01", "tema_01", [("c1", "Constitución Española", _TEXTO_LARGO)])
    with patch.dict(os.environ, {"CRON_SECRET_KEY": "secreta"}):
        sin_clave = client.post("/tareas/exportar-temario")
        con_clave = client.post("/tareas/exportar-temario", headers={"X-Cron-Key": "secreta"})

    assert sin_clave.status_code == 401
    assert con_clave.status_code == 200
    assert "AUXILIAR/bloque_01/tema_01.md" in con_clave.get_json()["archivos"]
    assert con_clave.headers["Cache-Control"] == "no-store"


# ---- escribir_export_temario


def test_el_escritor_sustituye_todo_salvo_git_y_crea_las_carpetas(tmp_path):
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "HEAD").write_text("ref")
    (tmp_path / "viejo").mkdir()
    (tmp_path / "viejo" / "tema.md").write_text("borrar")
    (tmp_path / "INFORME.md").write_text("antiguo")

    n = escribir_export_temario.escribir({"GACE/bloque_01/tema_01.md": "nuevo", "INFORME.md": "informe nuevo"}, tmp_path)

    assert n == 2
    assert (tmp_path / "GACE/bloque_01/tema_01.md").read_text() == "nuevo"
    assert (tmp_path / "INFORME.md").read_text() == "informe nuevo"
    assert not (tmp_path / "viejo").exists()
    assert (tmp_path / ".git" / "HEAD").read_text() == "ref"


@pytest.mark.parametrize("ruta", ["../fuera.md", "/etc/passwd.md", "a/../../b.md", "script.sh", ""])
def test_el_escritor_rechaza_rutas_peligrosas(tmp_path, ruta):
    with pytest.raises(ValueError):
        escribir_export_temario.escribir({ruta: "x"}, tmp_path)
    assert not list(Path(tmp_path).iterdir())  # no ha tocado nada


def test_el_mismo_texto_en_oposiciones_distintas_no_es_un_hallazgo(db):
    _sembrar_tema(db, "AGE", "bloque_06", "tema_01", [("a", "Ofimática", _TEXTO_LARGO)])
    _sembrar_tema(db, "AUXILIAR", "bloque_02", "tema_05", [("a", "Ofimática", _TEXTO_LARGO)])

    informe = exportar_temario.generar_export(db)["archivos"]["INFORME.md"]

    assert "Texto duplicado en varias fichas de la misma oposición (0)" in informe
    assert "1 textos se repiten entre distintas oposiciones" in informe


def test_si_los_titulos_son_epigrafes_el_informe_no_acusa_a_la_ley(db):
    _sembrar_tema(db, "AGE", "bloque_04", "tema_02", [("c1", "1. SELECCIÓN DE PERSONAL", _TEXTO_LARGO)])
    leyes = {"BOE-A-2015-11719": {"nombre": "Real Decreto Legislativo 5/2015, Estatuto Básico del Empleado Público",
                                  "bloque_tema": [("AGE", "bloque_04", "tema_02")]}}

    with patch.object(exportar_temario, "LEYES_VIGILADAS", leyes):
        informe = exportar_temario.generar_export(db)["archivos"]["INFORME.md"]

    assert "los títulos son epígrafes, no nombres de norma" in informe
    assert "ninguna ficha parece ser de esta ley" not in informe
