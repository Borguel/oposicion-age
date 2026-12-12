"""Muestra el índice de bloques (id y título) de normas del BOE, para fijar especificaciones.
Solo lectura. USO: python indice_norma_boe.py BOE-A-... [BOE-A-...]"""
import sys

import cargar_temario_gace_iii1 as base


def recoger(d, salida):
    if isinstance(d, dict):
        if isinstance(d.get("id"), str):
            salida.append((d["id"], str(d.get("titulo") or d.get("title") or "")[:90]))
        for v in d.values():
            recoger(v, salida)
    elif isinstance(d, list):
        for v in d:
            recoger(v, salida)


def main(ids):
    for boe_id in ids:
        meta = base._get(f"{base.BASE_BOE}/legislacion-consolidada/id/{boe_id}/metadatos").json()
        titulo = ""
        for n in base._recoger_normas(meta, []):
            titulo = n.get("titulo", "")
            break
        indice = base._get(f"{base.BASE_BOE}/legislacion-consolidada/id/{boe_id}/texto/indice").json()
        filas = []
        recoger(indice, filas)
        print(f"\n### {boe_id} | {titulo[:100]} | {len(filas)} bloques")
        print("  " + " ; ".join(f"{i}={t[:40]}" for i, t in filas[:70]))


if __name__ == "__main__":
    main(sys.argv[1:])
