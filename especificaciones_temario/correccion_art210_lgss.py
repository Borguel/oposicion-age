"""RDLeg 8/2015 (LGSS), art. 210 (cuantía de la pensión de jubilación): en la ficha guardada quedó pegada, entre el apartado 3 y el 4, una nota de historia
del BOE («Téngase en cuenta de esta actualización de los apartados 2 y 3, establecida por el art. 1.1 del Real Decreto-ley 11/2024… entra en vigor el 1 de abril
de 2025… Redacción anterior: …») con la redacción ANTIGUA de los apartados 2 y 3. Esa reforma ya está en vigor (1-4-2025), así que la nota no avisa de nada y su
«Redacción anterior» confunde. Se quita el tramo entre el inicio de la nota y el apartado 4. Lo aplica `actualizar_fichas_propias.py` (preview, backup)."""

OPERACIONES = [
    {"op": "AGE", "bloque": "bloque_04", "tema": "tema_09", "recortar": {
        "sub_div_030": {"desde": "Téngase en cuenta de esta actualización de los apartados 2 y 3, establecida por el art. 1.1 del Real Decreto-ley 11/2024",
                        "hasta": "4. Cuando para determinar la cuantía de una pensión de jubilación anticipada", "max": 5000}}},
]
