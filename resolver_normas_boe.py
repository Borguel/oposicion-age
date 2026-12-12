"""Resuelve en la API de datos abiertos del BOE el identificador y el título de una lista de
normas (solo lectura). Sirve para fijar ids verificados antes de cargar temario.

USO: python resolver_normas_boe.py   (sin credenciales; solo internet)"""
import json

import cargar_temario_gace_iii1 as base

NORMAS = [
    ("Reglamento del Congreso", "Reglamento del Congreso de los Diputados", "Congreso"),
    ("Reglamento del Senado", "Texto refundido del Reglamento del Senado", "Senado"),
    ("Código Civil", "1889", "Código Civil"),
    ("Ley 9/2017 (LCSP)", "9/2017", "Contratos del Sector Público"),
    ("Ley 38/2003 (Subvenciones)", "38/2003", "Subvenciones"),
    ("Ley Orgánica 2/2012", "2/2012", "Estabilidad Presupuestaria"),
    ("Real Decreto 887/2006", "887/2006", "Subvenciones"),
    ("Estatuto de los Trabajadores", "2/2015", "Estatuto de los Trabajadores"),
    ("Ley General de la Seguridad Social", "8/2015", "Seguridad Social"),
    ("Ley 53/1984", "53/1984", "Incompatibilidades"),
    ("Real Decreto 598/1985", "598/1985", "incompatibilidades"),
    ("Clases Pasivas RDLeg 670/1987", "670/1987", "Clases Pasivas"),
    ("Real Decreto 375/2003", "375/2003", "Mutualismo Administrativo"),
    ("IV Convenio Único", "13 de mayo de 2019", "IV Convenio colectivo único"),
    ("Real Decreto 725/1989", "725/1989", "anticipos de caja fija"),
    ("Real Decreto 640/1987", "640/1987", "pagos librados"),
    ("Orden 30 julio 1992", "30 de julio de 1992", "Pagos a justificar"),
    ("Ley Orgánica 2/1982", "2/1982", "Tribunal de Cuentas"),
    ("Ley 19/2013", "19/2013", "transparencia"),
    ("Real Decreto 424/2017", "424/2017", "control interno"),
    ("Ley 1/2000 LEC", "1/2000", "Enjuiciamiento Civil"),
    ("Ley 3/2015 Alto Cargo", "3/2015", "ejercicio del alto cargo"),
    ("Reglamento (UE) 2016/679", "2016/679", "protección de las personas físicas"),
    ("Ley 11/2007?", "6/2020", "servicios electrónicos de confianza"),
    ("Real Decreto 311/2022 ENS", "311/2022", "Esquema Nacional de Seguridad"),
    ("Real Decreto 4/2010 ENI", "4/2010", "Interoperabilidad"),
]


def main():
    for nombre, numero, palabra in NORMAS:
        try:
            ident, titulo = base.resolver_id_boe(numero=numero, palabras=palabra)
            print(f"OK  {nombre}: {ident} | {titulo[:110]}")
        except Exception as e:
            print(f"??  {nombre}: {str(e)[:100]}")


if __name__ == "__main__":
    main()
