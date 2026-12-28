#!/usr/bin/env python3
"""Comprueba estructura, rutas citadas y cobertura de la spec. No juzga si la explicación es correcta."""
import re, sys
from pathlib import Path

SECCIONES = ["Resumen", "Componentes", "Diagrama", "Flujos", "Datos", "Interfaces",
             "Límites de confianza", "Decisiones", "Dudas"]
ESTADOS = {"Implementado", "Parcial", "Falta", "No verificado"}
ID = r"(?:RF|RNF)-\d{3}"

def citas(texto):
    return [r.strip() for grupo in re.findall(r"\[verificado:([^\]]*)\]", texto)
            for r in grupo.split(",")]

def revisar_cita(raiz, cita):
    m = re.match(r"^`?(.+?)`?(?::(\d+)(?:-(\d+))?)?$", cita)
    if not m:
        return f"cita vacía"
    p = (raiz / m[1]).resolve()
    if not p.is_relative_to(raiz) or not p.is_file():
        return f"no existe: {cita}"
    fin = int(m[3] or m[2] or 0)
    if fin > len(p.read_text(errors="ignore").splitlines()):
        return f"línea fuera de rango: {cita}"

def revisar(raiz):
    raiz = raiz.resolve()
    arq, spec, brechas = (raiz / "docs" / n for n in ("arquitectura.md", "spec.md", "brechas.md"))
    if not arq.is_file():
        return ["falta docs/arquitectura.md"]
    texto = arq.read_text(encoding="utf-8")
    errores = [f"arquitectura: falta la sección '{s}'" for s in SECCIONES
               if not re.search(rf"(?m)^## +{s}", texto)]
    if "```mermaid" not in texto:
        errores.append("arquitectura: falta el diagrama mermaid")
    if not re.search(r"\[(verificado:|inferido\]|propuesto\])", texto):
        errores.append("arquitectura: ninguna afirmación está marcada")
    modo = re.search(r"(?m)^Modo: *(nuevo|existente)", texto)
    if not modo:
        errores.append("arquitectura: falta 'Modo: nuevo' o 'Modo: existente'")
    existente = bool(modo and modo[1] == "existente")
    if existente and not brechas.is_file():
        errores.append("falta docs/brechas.md")
    if brechas.is_file():
        b = brechas.read_text(encoding="utf-8")
        filas = re.findall(rf"(?m)^\| *({ID}) *\| *([^|]*?) *\| *([^|]*?) *\|", b)
        for i, estado, evidencia in filas:
            if estado not in ESTADOS:
                errores.append(f"brechas {i}: estado '{estado}' no válido")
            if estado in {"Implementado", "Parcial"} and not citas(evidencia):
                errores.append(f"brechas {i}: '{estado}' sin evidencia verificada")
        if spec.is_file():
            pedidos = set(re.findall(rf"(?m)^\| *({ID}) *\|", spec.read_text(encoding="utf-8")))
            vistos = {f[0] for f in filas}
            errores += [f"brechas: falta {i} de la spec" for i in sorted(pedidos - vistos)]
            errores += [f"brechas: {i} no está en la spec" for i in sorted(vistos - pedidos)]
        texto += b
    errores += [e for c in citas(texto) if (e := revisar_cita(raiz, c))]
    return errores

if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Uso: check_docs.py CARPETA_DEL_PROYECTO")
    e = revisar(Path(sys.argv[1]).expanduser())
    print("\n".join(e) if e else "OK: estructura, citas y cobertura correctas")
    sys.exit(1 if e else 0)
