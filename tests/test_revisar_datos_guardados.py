from revisar_datos_guardados import senales_documento


def test_un_test_normal_no_da_senales():
    assert senales_documento("0b6e1d7e-1111", {
        "tipo": "oficial", "oposicion": "AGE", "temas": ["bloque_01-tema_01"],
        "preguntas": [{"pregunta": "Si a < b y b > c", "opciones": {"A": "1", "B": "2"}, "imagen": ""}],
    }) == set()


def test_detecta_contenido_manipulado():
    s = senales_documento('t"1', {
        "nombre_archivo": 'x" onmouseover="a.pdf',
        "preguntas": [{"opciones": {"<img src=x>": "1"}, "imagen": 'x" onerror="a'}],
    })
    assert s == {"id anómalo", "nombre_archivo con caracteres de marcado", "letra de opción anómala", "imagen que no es de la web",
                 "texto con marcado activo en preguntas"}


def test_describir_marcado_resume_sin_mostrar_el_texto():
    from revisar_datos_guardados import describir_marcado
    d = describir_marcado("Apuntes de Ana <img src=x onerror=\"fetch('https://otro.example/a')\">.pdf")
    assert d["etiquetas"] == ["img"] and d["eventos"] == ["onerror"] and d["funciones"] == ["fetch"] and d["dominios"] == ["otro.example"]
    assert "Ana" not in str(d)
