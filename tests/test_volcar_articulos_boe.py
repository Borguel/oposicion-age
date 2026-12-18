import pytest

import volcar_articulos_boe as v


def test_parsea_numeros_y_rangos():
    assert v.parsear("BOE-A-2000-323:815,451-454") == ("BOE-A-2000-323", [815, (451, 454)])


@pytest.mark.parametrize("malo", ["BOE-A-2000-323", "XX-1:5", "BOE-A-2000-323:"])
def test_rechaza_argumentos_mal_formados(malo):
    with pytest.raises(ValueError):
        v.parsear(malo)
