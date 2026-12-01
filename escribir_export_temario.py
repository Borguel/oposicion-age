"""Escribe en una carpeta el JSON que devuelve POST /tareas/exportar-temario
(ver exportar_temario.py). Lo usa el workflow exportar-temario.yml para volcar
la copia del temario a la rama `temario-export`.

Sustituye por completo el contenido anterior (salvo .git) para que lo borrado
del temario también desaparezca de la copia, y rechaza rutas peligrosas
(absolutas o con "..") por si el JSON no fuera de fiar.

Uso: python escribir_export_temario.py export.json carpeta_destino"""
import json
import shutil
import sys
from pathlib import Path, PurePosixPath


def _ruta_segura(ruta):
    p = PurePosixPath(ruta)
    return not p.is_absolute() and ".." not in p.parts and p.suffix == ".md" and bool(p.parts)


def escribir(archivos, destino):
    destino = Path(destino)
    destino.mkdir(parents=True, exist_ok=True)
    invalidas = [r for r in archivos if not _ruta_segura(r)]
    if invalidas:
        raise ValueError(f"Rutas no permitidas en la exportación: {invalidas[:5]}")
    for hijo in destino.iterdir():
        if hijo.name == ".git":
            continue
        shutil.rmtree(hijo) if hijo.is_dir() else hijo.unlink()
    for ruta, contenido in archivos.items():
        fichero = destino / ruta
        fichero.parent.mkdir(parents=True, exist_ok=True)
        fichero.write_text(contenido, encoding="utf-8")
    return len(archivos)


if __name__ == "__main__":
    datos = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    if "archivos" not in datos or not datos["archivos"]:
        raise SystemExit("La respuesta no trae archivos: no se toca la copia anterior")
    print(f"{escribir(datos['archivos'], sys.argv[2])} archivos escritos; resumen: {datos.get('resumen')}")
