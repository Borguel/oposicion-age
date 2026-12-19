"""Oposición privada de Las Rozas (LI-01/2024): especificación del temario coherente con el Anexo I y con el catálogo."""
import oposiciones
from especificaciones_temario import rozas_aux as r


def test_el_temario_tiene_los_25_temas_del_anexo_i_en_7_bloques():
    assert len(r.TEMAS) == 25 and set(r.NUMERACION_ANEXO) == set(range(1, 26))
    assert sorted(r.NUMERACION_ANEXO.values()) == sorted(r.TEMAS)
    assert {ruta.split("/")[0] for ruta in r.TEMAS} == set(r.BLOQUES) and len(r.BLOQUES) == 7
    # cada bloque trae los temas del Anexo I que le corresponden (1-3, 4-6, 7-15, 16-17, 18-20, 21-23, 24-25)
    por_bloque = {}
    for n, ruta in r.NUMERACION_ANEXO.items():
        por_bloque.setdefault(ruta.split("/")[0], []).append(n)
    assert [sorted(v) for _b, v in sorted(por_bloque.items())] == [[1, 2, 3], [4, 5, 6], list(range(7, 16)), [16, 17], [18, 19, 20], [21, 22, 23], [24, 25]]


def test_cada_tema_sale_del_boe_con_su_guarda_de_titulo():
    for ruta, spec in r.TEMAS.items():
        assert spec["titulo"].strip() and spec["fuentes"], ruta
        for fuente in spec["fuentes"]:
            assert fuente["boe_id"].startswith("BOE-A-") and fuente["guarda_titulo"] and fuente["articulos"], (ruta, fuente)


def test_la_oposicion_esta_en_el_catalogo_como_privada_y_con_su_coleccion():
    datos = oposiciones.OPOSICIONES["AUXILIAR_ROZAS"]
    assert datos["oculta"] is True and datos["simulacro_oficial"] is None
    assert datos["coleccion_temario"] == r.COLECCION == "Temario Auxiliar Las Rozas"
    assert oposiciones.penalizacion_fallo("AUXILIAR_ROZAS") == 0.4
