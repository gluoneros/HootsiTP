#!/usr/bin/env python3
"""datos | revisar | cerrar  PROYECTO [--aprobado]"""
import collections, datetime, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "sprint-planner/scripts"))
import sprint

SECCIONES = ["Lo que funcionó", "Lo que no funcionó", "Ajustes críticos", "Ajustes deseables", "Optimizaciones"]
ACCIONES = SECCIONES[2:]

def rutas(raiz):
    b = sprint.activo(raiz)
    if not b or not b.is_file(): sys.exit("No hay backlog activo")
    n = re.search(r"sprint(\d{3})", b.name)[1]
    d = raiz / "docs"
    return n, b, d / f"documentacion-backlog-sprint{n}.md", d / f"postmortem-sprint{n}.md"

def seccion(texto, titulo):
    m = re.search(rf"(?ms)^## +(?:\d+\. *)?{titulo}[^\n]*\n(.*?)(?=^## |\Z)", texto)
    return m[1].strip() if m else ""

def veredicto(doc):
    v = re.findall(r"(?m)^### \S+ · (CUMPLIDO|NO CUMPLIDO|VERIFICACIÓN NO VÁLIDA|PENDIENTE[^\n]*)$", doc)
    return v[-1] if v else None

def datos(raiz):
    n, backlog, fdoc, salida = rutas(raiz)
    if salida.exists(): sys.exit(f"{salida.name} ya existe; edítalo")
    texto, doc = sprint.leer(backlog), sprint.leer(fdoc)
    v = veredicto(doc)
    if not v: sys.exit("Falta la verificación final: ejecuta tickets.py verificar-sprint")
    ts = sprint.tickets(texto)
    plan = [t for t in ts if "-BUG" not in t["id"]]
    bugs = [t for t in ts if "-BUG" in t["id"]]
    sp = lambda l: sum(int(t["sp"]) for t in l if t["sp"].isdigit())
    agentes = collections.Counter(re.findall(r"(?m)^- Agente: *(\S+)", doc))
    errores = [l for l in seccion(doc, "Errores y bloqueos").splitlines() if re.match(r"- S\d{3}-", l)]
    reintentos = collections.Counter(re.match(r"- (\S+)", l)[1] for l in errores)
    pruebas = sprint.leer(raiz / f"docs/resultados-pruebas-sprint{n}.md")
    pasadas = re.findall(r"(?m)^## (.+)$", pruebas)
    cobertura = re.findall(r"(?m)^- Cobertura después: *(.+)$", pruebas)
    dod = re.findall(r"(?m)^- \[([ xX])\] *(DOD-\d+):", texto)
    lineas = [f"# Postmortem — Sprint {n}", f"Fecha: {datetime.date.today()} · Estado: borrador", "",
        "## Resultado", "| Métrica | Valor |", "|---|---|",
        f"| Veredicto del DoD | {v} |",
        f"| DoD cumplido | {sum(m != ' ' for m, _ in dod)}/{len(dod)} |",
        f"| Tickets planificados terminados | {sum(t['estado'] == 'hecho' for t in plan)}/{len(plan)} |",
        f"| SP terminados / planificados | {sp([t for t in plan if t['estado'] == 'hecho'])}/{sp(plan)} |",
        f"| Defectos hallados por pruebas | {len(bugs)} |",
        f"| Intentos fallidos | {len(errores)} |",
        f"| Tickets con reintentos | {', '.join(f'{k} ({v})' for k, v in reintentos.items()) or 'ninguno'} |",
        f"| Tickets por agente | {', '.join(f'{k}: {v}' for k, v in agentes.items()) or 'sin datos'} |",
        f"| Cobertura final | {cobertura[-1] if cobertura else 'no medida'} |",
        "", "## Pasadas de pruebas", *([f"- {p}" for p in pasadas] or ["- No hay resultados de pruebas"]), ""]
    for s in SECCIONES:
        lineas += [f"## {s}"]
        if s in ACCIONES:
            lineas += ["| ID | Acción | Causa que ataca | Cómo se sabrá |", "|---|---|---|---|"]
        lineas += [""]
    salida.write_text("\n".join(lineas), encoding="utf-8")
    print(salida)

def revisar(raiz):
    n, _, _, salida = rutas(raiz)
    t = sprint.leer(salida)
    if not t: return ["falta el postmortem: ejecuta 'datos'"]
    err = [f"sección vacía: {s}" for s in SECCIONES[:2] if not seccion(t, s)]
    vistos = set()
    for s in ACCIONES:
        cuerpo = seccion(t, s)
        filas = [[x.strip() for x in l.strip("|").split("|")] for l in cuerpo.splitlines() if re.match(rf"\| *A{n}-\d+", l)]
        if not filas and "Ninguno" not in cuerpo and "Ninguna" not in cuerpo:
            err.append(f"{s}: añade acciones A{n}-1... o escribe 'Ninguno'")
        for f in filas:
            if len(f) < 4 or not all(f[:4]): err.append(f"{f[0]}: incompleta")
            if f[0] in vistos: err.append(f"{f[0]}: ID duplicado")
            vistos.add(f[0])
        if s == "Ajustes críticos" and len(filas) > 3: err.append("máximo 3 ajustes críticos")
    return err

def cerrar(raiz, aprobado):
    n, _, fdoc, salida = rutas(raiz)
    if not aprobado: sys.exit("Requiere la aprobación del usuario (--aprobado)")
    err = revisar(raiz)
    v = veredicto(sprint.leer(fdoc))
    if v != "CUMPLIDO": err.append(f"el sprint no se cierra con veredicto {v}")
    if err: sys.exit("\n".join(err))
    salida.write_text(sprint.leer(salida).replace("Estado: borrador", "Estado: aprobado"), encoding="utf-8")
    f = raiz / "docs/sprints.md"
    lineas = sprint.leer(f).split("\n")
    for i, l in enumerate(lineas):
        if re.match(rf"\| *{n} *\|", l):
            c = l.rstrip().rstrip("|").split("|"); c[-1] = " Cerrado "
            hechos = sum(int(t["sp"]) for t in sprint.tickets(sprint.leer(rutas(raiz)[1]))
                         if t["estado"] == "hecho" and t["sp"].isdigit() and "-BUG" not in t["id"])
            c[-2] = f" {hechos} "
            lineas[i] = "|".join(c) + "|"
    f.write_text("\n".join(lineas), encoding="utf-8")
    print(f"Sprint {n} cerrado")

if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in {"datos", "revisar", "cerrar"}:
        sys.exit(__doc__)
    orden, raiz = sys.argv[1], Path(sys.argv[2]).expanduser()
    if orden == "datos": datos(raiz)
    elif orden == "cerrar": cerrar(raiz, "--aprobado" in sys.argv)
    else:
        e = revisar(raiz); print("\n".join(e) if e else "OK: postmortem completo"); sys.exit(1 if e else 0)
