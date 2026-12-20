import alinear_titulos_programa_oficial as al

ESPERADO = {"AUXILIAR": 28, "AGE": 45, "GACE": 58, "GESTION_PROCESAL": 68, "TRAMITACION_PROCESAL": 37, "AUXILIO_JUDICIAL": 26}


def test_el_programa_tiene_todos_los_temas_de_cada_oposicion():
    p = al.cargar_programa()
    assert {k: len(v) for k, v in p.items()} == ESPERADO
    for op, temas in p.items():
        assert all(t.strip() and len(t) > 15 for t in temas.values()), op
        assert not any(x in t for t in temas.values() for x in ("cve:", "ANEXO", "VI.", "Verificable")), op  # sin restos de la maquetación del BOE


def test_diferencias_ignora_mayusculas_tildes_y_signos():
    prog = {"b/t1": "El Explorador de Windows. Gestión de carpetas.", "b/t2": "Word 365"}
    act = {"b/t1": "el explorador de windows gestion de carpetas", "b/t2": "Word"}
    assert al.diferencias(prog, act) == [("b/t2", "Word", "Word 365")]
