#!/usr/bin/env python3
"""Comprueba la estructura y trazabilidad de una spec. No juzga su contenido."""
import re, sys
from pathlib import Path

SECCIONES = ["Contexto", "Objetivos", "Alcance", "Interfaces y API", "Requisitos", "Escenarios",
             "Verificación", "Decisiones", "Supuestos y riesgos", "Preguntas abiertas"]

def revisar(texto):
    partes = re.split(r"(?m)^## +(?:\d+\. *)?", texto)
    sec = {p.splitlines()[0].strip(): "\n".join(p.splitlines()[1:]) for p in partes[1:] if p.strip()}
    buscar = lambda n: next((v for k, v in sec.items() if k.startswith(n)), None)
    errores = [f"falta o está vacía la sección '{s}'" for s in SECCIONES if not (buscar(s) or "").strip()]
    reqs = dict(re.findall(r"(?m)^\| *((?:RF|RNF)-\d{3}) *\|[^|]*\| *([^|]*?) *\|", buscar("Requisitos") or ""))
    ids = re.findall(r"(?m)^\| *((?:RF|RNF)-\d{3}) *\|", buscar("Requisitos") or "")
    errores += [f"{i}: ID duplicado" for i in sorted({x for x in ids if ids.count(x) > 1})]
    if not ids:
        errores.append("no hay requisitos")
    esc = buscar("Escenarios") or ""
    en_esc = set()
    for bloque in re.split(r"(?m)^### +", esc)[1:]:
        titulo = bloque.splitlines()[0]
        refs = re.findall(r"(?:RF|RNF)-\d{3}", titulo)
        if not refs: errores.append(f"escenario sin requisito: {titulo}")
        en_esc.update(refs)
        errores += [f"{titulo}: falta '{p}'" for p in ("Dado", "Cuando", "Entonces")
                    if not re.search(rf"(?m)^- *{p}\b", bloque)]
    verif = set(re.findall(r"(?m)^\| *((?:RF|RNF)-\d{3}) *\|", buscar("Verificación") or ""))
    errores += [f"{i}: sin verificación" for i in ids if i not in verif]
    errores += [f"{i}: Must sin escenario" for i, p in reqs.items()
                if i.startswith("RF") and p == "Must" and i not in en_esc]
    errores += [f"{i}: citado pero no definido" for i in sorted((en_esc | verif) - set(ids))]
    errores += [f"marcador pendiente: {m}" for m in sorted(set(re.findall(r"\b(?:TBD|TODO)\b|<[^>\n]{3,}>", texto)))]
    return errores

if __name__ == "__main__":
    if len(sys.argv) != 2 or not Path(sys.argv[1]).is_file():
        sys.exit("Uso: check_spec.py docs/spec.md")
    e = revisar(Path(sys.argv[1]).read_text(encoding="utf-8"))
    print("\n".join(e) if e else "OK: estructura y trazabilidad completas")
    sys.exit(1 if e else 0)
