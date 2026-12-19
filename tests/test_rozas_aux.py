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


def test_las_notas_de_historia_legislativa_del_boe_se_quitan_del_temario():
    import boe_texto

    texto = (
        "Artículo 13.\n1. La creación de municipios se regula por la legislación autonómica.\n"
        "Se modifica el apartado 2 por el art. 128.1 del Real Decreto-ley 6/2023, de 19 de diciembre. Ref. BOE-A-2023-25758#a1-40 "
        "Téngase en cuenta, para los procedimientos de desanexión iniciados, lo que establece la disposición transitoria 9.\n"
        "Se añade la letra q) al apartado 2 por la disposición final 3.1 de la Ley 4/2026, de 1 de octubre. Ref. BOE-A-2026-20528#df-3"
    )
    limpio = boe_texto.quitar_notas_consolidadas(texto)
    assert limpio == "Artículo 13.\n1. La creación de municipios se regula por la legislación autonómica."
    # un artículo que empieza como una nota pero es texto de la norma NO se toca
    legal = "Se modifica el presupuesto cuando lo acuerde el Pleno, previo informe del Interventor."
    assert boe_texto.quitar_notas_consolidadas(legal) == legal


def test_toda_fuente_del_temario_de_las_rozas_limpia_las_notas_y_no_trae_articulos_ajenos():
    assert all(fuente["limpiar_notas"] for spec in r.TEMAS.values() for fuente in spec["fuentes"])
    ruta = "bloque_02/tema_03"
    assert r.TEMAS[ruta]["fuentes"][0]["sin"] == ["70 ter"]  # urbanismo: fuera de «ordenanzas y reglamentos»


def test_el_filtro_sin_y_la_limpieza_se_aplican_al_construir_las_fichas():
    import reemplazar_temario as rt

    def falso_descargar(boe_id, articulos, desde, hasta):
        return "Ley 7/1985 Régimen Local", [
            ("a70", "Artículo 70", "Artículo 70.\nLas sesiones del Pleno son públicas.\nSe modifica por el art. 1 de la Ley X. Ref. BOE-A-2000-1#a1"),
            ("a70t", "Artículo 70 ter", "Artículo 70 ter.\nAlteración de la ordenación urbanística."),
        ], [], []

    spec = {"propias": [], "fuentes": [{"boe_id": "BOE-A-1985-5392", "norma": "Ley 7/1985", "guarda_titulo": "Régimen Local",
                                          "articulos": [70], "limpiar_notas": True, "sin": ["70 ter"]}]}
    fichas, _ = rt.construir_fichas(spec, descargar=falso_descargar, dividir=lambda t: [{"texto": t}])
    assert len(fichas) == 1 and "urbanística" not in fichas[0]["texto"] and "Ref. BOE" not in fichas[0]["texto"]
    assert "Las sesiones del Pleno son públicas." in fichas[0]["texto"]
