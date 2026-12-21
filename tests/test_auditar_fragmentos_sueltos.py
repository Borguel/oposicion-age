import auditar_fragmentos_sueltos as a

PAL = " ".join(f"palabra{i}" for i in range(60))
BOE = {
    "art:1": {"titulo": "Artículo 1", "derogado": False, "texto": "Artículo 1. Uno.\n" + " ".join(f"alfa{i}" for i in range(60))},
    "art:2": {"titulo": "Artículo 2", "derogado": False, "texto": "Artículo 2. Dos.\n" + " ".join(f"beta{i}" for i in range(60))},
    "art:3": {"titulo": "Artículo 3", "derogado": False, "texto": "Artículo 3. Tres.\n" + " ".join(f"gamma{i}" for i in range(60))},
}
A1 = " ".join(f"alfa{i}" for i in range(60))
B2 = " ".join(f"beta{i}" for i in range(60))
G3 = " ".join(f"gamma{i}" for i in range(60))


def _f(*textos):
    return [{"id": f"f{i}", "texto": t} for i, t in enumerate(textos)]


def test_cabeza_que_continua_el_precepto_anterior_no_se_marca():
    fichas = _f("Artículo 1. Uno.\n" + " ".join(f"alfa{i}" for i in range(30)), " ".join(f"alfa{i}" for i in range(30, 60)) + "\nArtículo 2. Dos.\n" + B2)
    assert a.analizar_norma(fichas, BOE) == []


def test_cabeza_duplicada_de_un_precepto_ya_guardado():
    fichas = _f("Artículo 1. Uno.\n" + A1, B2 + "\nArtículo 3. Tres.\n" + G3, "Artículo 2. Dos.\n" + B2)
    r = a.analizar_norma(fichas, BOE)
    assert [(x["clase"], x["precepto"]) for x in r] == [("duplicado", "art:2")]


def test_cabeza_de_un_precepto_incompleto_o_huerfano():
    corto = "Artículo 2. Dos.\n" + " ".join(f"beta{i}" for i in range(20))
    fichas = _f("Artículo 1. Uno.\n" + A1, " ".join(f"beta{i}" for i in range(20, 60)) + "\nArtículo 3. Tres.\n" + G3, corto)
    assert [(x["clase"], x["precepto"]) for x in a.analizar_norma(fichas, BOE)] == [("incompleto", "art:2")]
    fichas = _f("Artículo 1. Uno.\n" + A1, B2 + "\nArtículo 3. Tres.\n" + G3)
    assert [(x["clase"], x["precepto"]) for x in a.analizar_norma(fichas, BOE)] == [("huerfano", "art:2")]
