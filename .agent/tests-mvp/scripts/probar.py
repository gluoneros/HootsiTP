#!/usr/bin/env python3
"""grupo G | sprint | integrar --aprobado.  Otro modelo escribe y ejecuta pruebas; los defectos crean tickets.
probar.py grupo S001-G1 --agente pi:qwen4 [--cobertura "CMD"] -- PRUEBAS
probar.py sprint --agente pi:qwen4 -- PRUEBAS ; probar.py integrar --aprobado -- PRUEBAS"""
import argparse, datetime, re, shlex, subprocess, sys
from pathlib import Path

AQUI = Path(__file__).resolve()
sys.path.insert(0, str(AQUI.parents[2] / "desarrollador-sprint/scripts"))
import tickets as tk  # trae también sprint
sprint = tk.sprint
PRUEBA = re.compile(r"(^|/)(tests?|__tests__|e2e|fixtures)/|(^|/)(test_[^/]*|conftest)\.py$|(_test\.\w+|\.(test|spec)\.[jt]sx?)$|(^|/)playwright\.config\.")

def autores(p, grupo):
    doc = sprint.leer(p.doc)
    ids = {t["id"] for t in p.datos()[0] if not grupo or t["grupo"] == grupo}
    return {m[1] for i, f in sprint.fichas(doc).items() if i in ids
            for m in re.finditer(r"(?m)^- Agente: *(\S+)", f)}

def esperado(p, grupo):
    """(referencia, caso) que el informe debe cubrir: criterios del grupo o, al final, también escenarios."""
    ts, fs = p.datos()
    casos, historias = [], set()
    for t in ts:
        if "-BUG" in t["id"] or (grupo and t["grupo"] != grupo): continue
        for _, c in sprint.casillas(fs.get(t["id"], ""), "Criterios de aceptación"):
            if m := re.match(r"\[(CA-\d+)\]", c): casos.append((t["id"], m[1]))
        linea = re.search(r"(?m)^- Historia o requisito:.*$", fs.get(t["id"], ""))
        historias.update(re.findall(r"HU-\d{3}", linea[0]) if linea else [])
    if not grupo:
        for b in re.findall(r"(?ms)^## +HU-\d{3}.*?(?=^## |\Z)", sprint.leer(p.raiz / "docs/historias_usuario.md")):
            hu = re.search(r"HU-\d{3}", b)[0]
            if hu in historias:
                casos += [(hu, e.strip()) for e in re.findall(r"(?m)^### +(.+)$", b)]
    return casos

def campos(reporte, tipo, n):
    out = []
    for l in reporte.splitlines():
        c = [x.strip() for x in l.strip().strip("|").split("|")]
        if c[0] == tipo and len(c) >= n: out.append(c[1:n])
    return out

def validar(p, ruta, reporte, casos, suite, pruebas_dir_cambios):
    err = []
    casos_r = {(a, b): (res, ev, fallaria) for a, b, res, ev, fallaria in campos(reporte, "CASO", 6)}
    defectos = campos(reporte, "DEFECTO", 7)
    for ref in casos:
        if ref not in casos_r: err.append(f"sin probar: {ref[0]} {ref[1]}"); continue
        res, ev, fallaria = casos_r[ref]
        if res not in {"PASA", "FALLA", "NO-EJECUTADO"}: err.append(f"{ref}: resultado no válido")
        if res == "PASA" and not ev.startswith("manual:"):
            f, _, nombre = ev.partition("::")
            if not (ruta / f).is_file() or nombre.split("::")[-1] not in (ruta / f).read_text(errors="ignore"):
                err.append(f"{ref}: la prueba citada no existe")
            if not fallaria: err.append(f"{ref}: falta cómo se comprobó que la prueba puede fallar")
        if res == "FALLA" and not any(d[1] == ref[0] for d in defectos):
            err.append(f"{ref}: falla sin DEFECTO")
    for c in pruebas_dir_cambios:
        estado, archivo = c
        if not PRUEBA.search(archivo): err.append(f"el probador modificó código del producto: {archivo}")
        elif "D" in estado: err.append(f"el probador borró una prueba: {archivo}")
    for d in defectos:
        f = ruta / d[3].partition("::")[0]
        if not f.is_file() or d[0] not in f.read_text(errors="ignore"):
            err.append(f"{d[0]}: su prueba debe existir y mencionar el ID en la marca de fallo esperado")
    if suite: err.append(f"la suite terminó con exit {suite}; los defectos van marcados como fallo esperado")
    return err, casos_r, defectos

def crear_tickets(p, defectos, grupo):
    """Un ticket S001-BUGn por defecto, en el grupo probado o en un grupo de defectos."""
    creados = []
    for did, ref, titulo, prueba, archivo, detalle in defectos:
        texto = sprint.leer(p.backlog)
        n = re.search(r"sprint(\d{3})", p.backlog.name)[1]
        previos = [int(x) for x in re.findall(rf"S{n}-BUG(\d+)", texto)]
        tid = f"S{n}-BUG{max(previos, default=0) + 1}"
        g = grupo
        if not g:
            abiertos = [x for x in re.findall(rf"(?m)^###? +\[(S{n}-G9\d)\]", texto) if x not in p.estado()["cerrados"]]
            g = abiertos[-1] if abiertos else f"S{n}-G{90 + len(re.findall(rf'S{n}-G9\d\]', texto))}"
        cab = "| ID | Ticket | SP | Prioridad | Dependencias | Estado |"
        if not re.search(rf"(?m)^###? +\[{g}\]", texto):
            bloque = f"### [{g}] Defectos\n\n{cab}\n|--|--|--|--|--|--|\n\n"
            marca = "## Definition of Done del sprint"
            texto = texto.replace(marca, bloque + marca) if marca in texto else texto + "\n" + bloque
        lineas, dentro, ultima, nombres = texto.split("\n"), False, None, []
        for i, l in enumerate(lineas):
            if m := re.match(r"^###? +\[?(S\d{3}-G\d+)\]?", l): dentro = m[1] == g
            elif dentro and l.startswith("|"):
                ultima = i
                c = [x.strip() for x in l.strip().strip("|").split("|")]
                if c[0] == "ID": nombres = c
        valores = {"ID": tid, "SP": "2", "Estado": "⬜", "Prioridad": "Alta", "Dependencias": "Ninguna",
                   "Deps": "Ninguna", "Severidad": "Alta"}
        fila = [valores.get(c, f"{did}: {titulo}".replace("|", "/") if i == 1 else "-") for i, c in enumerate(nombres)]
        lineas.insert(ultima + 1, "| " + " | ".join(fila) + " |")
        texto = "\n".join(lineas)
        ficha = (f"### [{tid}] {did}: {titulo}\n- Historia o requisito: {ref}\n- Cambio: corregir: {detalle}\n"
                 f"- Archivos: `{archivo}` · `{prueba.partition('::')[0]}`\n- Interfaces: Ninguna\n"
                 f"- Criterios de aceptación:\n  - [ ] [CA-1] `{prueba}` pasa sin la marca de fallo esperado\n"
                 f"- Pasos:\n  - [ ] 1. Quitar la marca de fallo esperado de `{prueba}` y ver que falla\n"
                 f"  - [ ] 2. Corregir la causa sin cambiar lo que la prueba espera\n"
                 f"- Verificación: suite completa → exit 0\n\n")
        marca = "## Definition of Done del sprint"
        texto = texto.replace(marca, ficha + marca) if marca in texto else texto.rstrip() + "\n\n" + ficha
        p.backlog.write_text(texto, encoding="utf-8")
        creados.append(tid)
    sprint.escribir_mapa(p.backlog)
    return creados

def cobertura(cmd, ruta):
    if not cmd: return "no medida"
    r = subprocess.run(shlex.split(cmd), cwd=ruta, capture_output=True, text=True)
    return (r.stdout.strip().splitlines() or ["sin salida"])[-1] if not r.returncode else f"el comando falló ({r.returncode})"

def probar(p, grupo, agente, pruebas, cmd_cob):
    ts = p.datos()[0]
    del_alcance = [t for t in ts if not grupo or t["grupo"] == grupo]
    if not del_alcance or any(t["estado"] != "hecho" for t in del_alcance): fallo("hay tickets sin terminar en el alcance")
    if not grupo and {t["grupo"] for t in ts} - set(p.estado()["cerrados"]): fallo("cierra antes todos los grupos")
    hechos = autores(p, grupo)
    base = agente.split(":")[0]
    if agente in hechos or (":" not in agente and any(a.split(":")[0] == base for a in hechos)):
        fallo(f"el probador debe ser distinto; desarrollaron: {', '.join(sorted(hechos))}")
    if not pruebas: fallo("indica las pruebas tras --")
    cmd, _ = tk.preparar(p, agente, tk.config(p))
    etiqueta = grupo or "sprint"
    if grupo:
        ruta, temporal = tk.rama_grupo(p, grupo), False
    else:
        ruta, temporal = p.wt / "pruebas", True
        if not ruta.exists():
            existe = not tk.git(p.raiz, "rev-parse", "--verify", "pruebas/sprint", check=False).returncode
            tk.git(p.raiz, "worktree", "add", str(ruta), *(["pruebas/sprint"] if existe else ["-b", "pruebas/sprint", "HEAD"]))
    if tk.git(ruta, "status", "--porcelain").stdout.strip(): fallo(f"{ruta} tiene cambios sin commit; revísalos")
    antes = cobertura(cmd_cob, ruta)
    casos = esperado(p, grupo)
    lista = "\n".join(f"- {a} | {b}" for a, b in casos)
    texto = (AQUI.parents[1] / "resources/prompt-pruebas.md").read_text(encoding="utf-8").format(
        alcance=etiqueta, casos=lista, backlog=p.backlog, docs=p.raiz / "docs", guias=AQUI.parents[1] / "resources",
        pruebas=" ".join(pruebas))
    proc = tk.ejecutar(cmd, texto, ruta, p.dir / f"pruebas-{etiqueta}.log")
    if motivo := tk.esperar(proc, ruta, p.dir / f"pruebas-{etiqueta}.log"): print(f"probador: {motivo}")
    reporte = sprint.leer(ruta / tk.REPORTE)
    (ruta / tk.REPORTE).unlink(missing_ok=True)
    salida = tk.git(ruta, "status", "--porcelain", "-z", "-uall", "--no-renames").stdout
    cambios = [(x[:2], x[3:]) for x in salida.split("\0") if x]
    suite = subprocess.run(pruebas, cwd=ruta, capture_output=True, text=True).returncode
    despues = cobertura(cmd_cob, ruta)
    err, casos_r, defectos = validar(p, ruta, reporte, casos, suite, cambios)
    pendientes = [r for r in casos if casos_r.get(r, ("",))[0] == "NO-EJECUTADO"]
    informe = p.raiz / f"docs/resultados-pruebas-sprint{re.search(r'sprint(\d{3})', p.backlog.name)[1]}.md"
    veredicto = ("NO VÁLIDO" if err else "CON DEFECTOS" if defectos else "INCOMPLETO" if pendientes else "APTO")
    filas = "\n".join(f"| {a} | {b} | {casos_r.get((a, b), ('SIN PROBAR', '-', '-'))[0]} | "
                      f"{casos_r.get((a, b), ('', '-', '-'))[1]} | {casos_r.get((a, b), ('', '-', '-'))[2]} |" for a, b in casos)
    seccion = (f"\n## {datetime.date.today()} · {etiqueta} · {veredicto}\n- Probador: {agente} · desarrolló: {', '.join(sorted(hechos))}\n"
               f"- Suite `{' '.join(pruebas)}`: exit {suite}\n- Cobertura antes: {antes}\n- Cobertura después: {despues}\n\n"
               f"| Referencia | Caso | Resultado | Evidencia | Puede fallar porque |\n|--|--|--|--|--|\n{filas}\n")
    creados = []
    if not err:
        creados = crear_tickets(p, defectos, grupo)
        for d, t in zip(defectos, creados): seccion += f"- {d[0]} → {t}: {d[2]} ({d[5]})\n"
        tk.git(ruta, "add", "-A")
        if tk.git(ruta, "diff", "--cached", "--quiet", check=False).returncode:
            tk.git(ruta, "commit", "-qm", f"pruebas {etiqueta}")
    else:
        seccion += "".join(f"- Problema: {e}\n" for e in err)
    previo = sprint.leer(informe) or f"# Resultados de pruebas\n"
    informe.write_text(previo + seccion, encoding="utf-8")
    p.anotar("Bitácora", f"- {datetime.date.today()} · pruebas de {etiqueta} por {agente}: {veredicto}")
    print(veredicto, *err, *[f"ticket nuevo: {t}" for t in creados], sep="\n")
    if err: print(f"Revisa {ruta} y descarta lo que no sirva antes de repetir.")
    elif temporal: print("Revisa las pruebas y ejecuta: probar.py integrar --aprobado -- <pruebas>")
    return veredicto == "APTO"

def integrar(p, aprobado, pruebas):
    ruta = p.wt / "pruebas"
    if not ruta.exists(): fallo("no hay pruebas finales pendientes de integrar")
    if not aprobado:
        print(tk.git(p.raiz, "diff", "--stat", "HEAD...pruebas/sprint").stdout); return
    if tk.git(p.raiz, "status", "--porcelain", "--", ".", ":(exclude)docs").stdout.strip(): fallo("hay cambios sin commit fuera de docs/")
    if tk.git(p.raiz, "merge", "--squash", "pruebas/sprint", check=False).returncode:
        tk.git(p.raiz, "reset", "--merge", check=False); fallo("conflicto al integrar las pruebas")
    if pruebas and subprocess.run(pruebas, cwd=p.raiz).returncode:
        tk.git(p.raiz, "reset", "--merge"); fallo("pruebas en rojo; no se hizo commit")
    tk.git(p.raiz, "add", "docs"); tk.git(p.raiz, "commit", "-qm", "pruebas finales del sprint")
    tk.git(p.raiz, "worktree", "remove", "--force", str(ruta)); tk.git(p.raiz, "branch", "-qD", "pruebas/sprint")
    print("Pruebas integradas")

fallo = tk.fallo

def main():
    argv, pruebas = sys.argv[1:], []
    if "--" in argv:
        i = argv.index("--"); argv, pruebas = argv[:i], argv[i + 1:]
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("orden", choices=["grupo", "sprint", "integrar"])
    a.add_argument("grupo", nargs="?")
    a.add_argument("--agente"); a.add_argument("--proyecto", default="."); a.add_argument("--cobertura")
    a.add_argument("--aprobado", action="store_true")
    x = a.parse_args(argv)
    p = tk.Proyecto(Path(x.proyecto).expanduser())
    if x.orden == "integrar": return integrar(p, x.aprobado, pruebas)
    if not x.agente: fallo("indica --agente")
    if x.orden == "grupo" and (not x.grupo or x.grupo in p.estado()["cerrados"]): fallo("indica un grupo sin cerrar")
    sys.exit(0 if probar(p, x.grupo if x.orden == "grupo" else None, x.agente, pruebas, x.cobertura) else 1)

if __name__ == "__main__":
    main()
