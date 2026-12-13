"""Genera docs/cobertura-temario-justicia.md: por cada tema oficial de Auxilio, Tramitación y Gestión, las normas y
artículos que lo desarrollan en la plataforma y lo que todavía falta (documentos que no están en el BOE consolidado).

Es una herramienta de LECTURA de las especificaciones (no toca Firestore ni la red).  Uso: python generar_cobertura_temario_justicia.py
"""
import os

from especificaciones_temario import justicia_comun as c
from especificaciones_temario import titulos_cortos as tc

RAIZ = os.path.dirname(os.path.abspath(__file__))

# Documentos que el programa oficial exige y que NO se pueden cargar desde el BOE consolidado (hay que aportarlos).
FALTA = {
    "Plan de Transparencia Judicial": ["CARTA"],
    "Instrucción 2/2003 del CGPJ (Código de conducta de usuarios de sistemas informáticos)": ["OFICINA"],
    "Real Decreto-ley 17/1977 sobre relaciones de trabajo (derecho de huelga)": ["SINDICAL"],
    "Reglamento del Registro Civil (Decreto de 14-11-1958), parte vigente": ["RC_GENERAL", "RC_ASIENTOS", "RC_PUBLICIDAD", "RC_TODO"],
    "Reglamentos de la UE: monitorio europeo (CE 1896/2006), título ejecutivo europeo (CE 805/2004), Bruselas I bis (UE 1215/2012)":
        ["MONITORIO", "EJEC"],
    "Norma vigente de jornada, horarios, vacaciones, permisos y licencias del personal de Justicia": ["CUERPOS_I"],
}


def _rangos(fu):
    a = fu.get("articulos", "todos")
    if a == "todos":
        return "completa"
    return ", ".join(str(x) if isinstance(x, int) else f"{x[0]}-{x[1]}" for x in a)


def _fuentes(topico):
    t = c.TOPICOS[topico]
    partes = [f"{f['norma']}" + ("" if f.get("articulos", "todos") == "todos" else f" (arts. {_rangos(f)})") for f in t.get("fuentes", [])]
    if t.get("propias"):
        partes += [f"texto propio: {p['titulo'][:50]}" for p in t["propias"]][:3]
    if t.get("copias"):
        partes.append("copia de fichas oficiales ya cargadas (UE / ofimática)")
    return "; ".join(partes) or "—"


def generar():
    out = ["# Cobertura del temario de Justicia (programa oficial Orden PJC/1549/2025)\n",
           "Generado por `generar_cobertura_temario_justicia.py`. Para cada tema: normas y artículos que lo desarrollan en la plataforma.\n",
           "## Documentos que faltan (no están en el BOE consolidado; hay que aportarlos)\n"]
    for doc, topicos in FALTA.items():
        out.append(f"- **{doc}** → afecta a los tópicos {', '.join(topicos)}")
    for clave, lista, bloques, cortos in (("GESTION", c.GESTION, c.BLOQUES_GESTION, tc.GESTION_PROCESAL),
                                          ("TRAMITACION", c.TRAMITACION, c.BLOQUES_TRAMITACION, tc.TRAMITACION_PROCESAL),
                                          ("AUXILIO", c.AUXILIO, c.BLOQUES_AUXILIO, tc.AUXILIO_JUDICIAL)):
        out.append(f"\n## {clave.capitalize()} ({len(lista)} temas)\n")
        out.append("| Tema | Título corto | Fuentes en la plataforma | Falta |")
        out.append("|---|---|---|---|")
        for n, topico in enumerate(lista, 1):
            falta = "; ".join(d.split(" (")[0] for d, ts in FALTA.items() if topico in ts) or ""
            out.append(f"| {n} | {cortos[n - 1]} | {_fuentes(topico)} | {falta} |")
    ruta = os.path.join(RAIZ, "docs", "cobertura-temario-justicia.md")
    with open(ruta, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    return ruta


if __name__ == "__main__":
    print(generar())
