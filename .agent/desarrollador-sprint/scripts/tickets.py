#!/usr/bin/env python3
"""Coordina agentes sobre el backlog. Solo este script escribe el backlog y su documentación.
disponibles | lanzar --agentes codex,pi [--max N] -- PRUEBAS | tomar ID --agente X
terminar ID -- PRUEBAS | liberar ID | cerrar-grupo G --aprobado [-- PRUEBAS]"""
import argparse, contextlib, datetime, json, os, re, subprocess, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "sprint-planner/scripts"))
import sprint  # lector de backlog compartido con planeación

AGENTES = {"codex": ["codex", "exec", "--sandbox", "workspace-write", "{prompt}"],
           "opencode": ["opencode", "run", "{prompt}"],
           "pi": ["pi", "-p", "{prompt}"]}
REPORTE = ".ticket-reporte.md"

def fallo(m): sys.exit(f"BLOQUEADO: {m}")

def git(donde, *a, check=True):
    r = subprocess.run(["git", "-C", str(donde), *a], capture_output=True, text=True)
    if check and r.returncode: fallo(f"git {' '.join(a)}: {r.stderr.strip() or r.stdout.strip()}")
    return r

class Proyecto:
    def __init__(self, ruta):
        self.raiz = Path(git(ruta, "rev-parse", "--show-toplevel").stdout.strip())
        self.dir = self.raiz / ".git" / "tickets"; self.dir.mkdir(exist_ok=True)
        self.wt = self.raiz.parent / f"{self.raiz.name}-wt"
        self.backlog = sprint.activo(self.raiz)
        if not self.backlog or not self.backlog.is_file(): fallo("no hay backlog activo en docs/")
        n = re.search(r"sprint(\d{3})", self.backlog.name)[1]
        self.doc = self.raiz / f"docs/documentacion-backlog-sprint{n}.md"
        ex = self.raiz / ".git/info/exclude"; ex.parent.mkdir(exist_ok=True)
        if REPORTE not in sprint.leer(ex):
            ex.write_text(sprint.leer(ex) + f"\n{REPORTE}\n")

    def estado(self):
        return json.loads(sprint.leer(self.dir / "estado.json") or '{"tomados": {}, "cerrados": []}')

    def guardar(self, e):
        (self.dir / "estado.json").write_text(json.dumps(e, indent=2))

    @contextlib.contextmanager
    def candado(self):
        f = self.dir / "lock"
        try: os.close(os.open(f, os.O_CREAT | os.O_EXCL))
        except FileExistsError: fallo(f"otra operación en curso; si no la hay, borra {f}")
        try: yield
        finally: f.unlink()

    def datos(self):
        t = sprint.leer(self.backlog)
        return sprint.tickets(t), sprint.fichas(t)

    def marcar(self, tid, simbolo, casillas=False):
        lineas = sprint.leer(self.backlog).split("\n")
        for i, l in enumerate(lineas):
            if re.match(rf"\| *{tid} *\|", l):
                c = l.rstrip().rstrip("|").split("|"); c[-1] = f" {simbolo} "
                lineas[i] = "|".join(c) + "|"
        t = "\n".join(lineas)
        if casillas and (f := sprint.fichas(t).get(tid)):
            t = t.replace(f, f.replace("- [ ]", "- [x]"))
        self.backlog.write_text(t, encoding="utf-8")
        sprint.escribir_mapa(self.backlog)

    def anotar(self, seccion, texto):
        """Añade texto al final de la sección de la documentación cuyo título contiene 'seccion'."""
        d = sprint.leer(self.doc)
        m = re.search(rf"(?m)^## .*{seccion}.*$", d)
        if not m:
            d += f"\n## {seccion}\n"; m = re.search(rf"(?m)^## .*{seccion}.*$", d)
        sig = re.search(r"(?m)^## ", d[m.end():])
        fin = m.end() + sig.start() if sig else len(d)
        self.doc.write_text(d[:fin].rstrip() + f"\n\n{texto}\n\n" + d[fin:], encoding="utf-8")

def archivos(ficha):
    linea = re.search(r"(?m)^- Archivos:.*$", ficha or "")
    return set(re.findall(r"`([^`]+)`", linea[0])) if linea else set()

def disponibles(p):
    """Pendientes con dependencias resueltas y sin archivos compartidos con otro ticket tomado."""
    ts, fs = p.datos(); e = p.estado(); por_id = {t["id"]: t for t in ts}
    ocupados = [archivos(fs.get(i)) for i in e["tomados"]]
    libres = []
    for t in ts:
        if t["estado"] != "pendiente" or t["id"] in e["tomados"] or t["grupo"] in e["cerrados"]: continue
        if not all(d in por_id and por_id[d]["estado"] == "hecho" and
                   (por_id[d]["grupo"] == t["grupo"] or por_id[d]["grupo"] in e["cerrados"]) for d in t["dep"]):
            continue
        a = archivos(fs.get(t["id"]))
        if any(not a or not o or a & o for o in ocupados): continue
        ocupados.append(a); libres.append(t)
    return libres

def rama_grupo(p, g):
    ruta = p.wt / f"grupo-{g}"
    if not ruta.exists():
        nueva = git(p.raiz, "rev-parse", "--verify", f"grupo/{g}", check=False).returncode
        git(p.raiz, "worktree", "add", str(ruta), *(["-b", f"grupo/{g}", "HEAD"] if nueva else [f"grupo/{g}"]))
    return ruta

def tomar(p, tid, agente):
    with p.candado():
        t = next((t for t in disponibles(p) if t["id"] == tid), None)
        if not t: fallo(f"{tid} no está disponible (estado, dependencias o archivos en uso)")
        rama_grupo(p, t["grupo"])
        ruta = p.wt / tid
        git(p.raiz, "worktree", "add", str(ruta), "-b", f"ticket/{tid}", f"grupo/{t['grupo']}")
        e = p.estado(); e["tomados"][tid] = {"agente": agente, "ruta": str(ruta), "grupo": t["grupo"], "intentos": 0}
        p.guardar(e); p.marcar(tid, "⏳")
    return ruta

def prompt(p, tid):
    base = Path(__file__).resolve().parents[1] / "resources/prompt-ticket.md"
    docs = sorted(str(f) for f in (p.raiz / "docs").glob("*.md"))
    return base.read_text(encoding="utf-8").format(id=tid, ficha=p.datos()[1][tid], docs="\n".join(docs))

def terminar(p, tid, pruebas):
    """Verifica, integra en la rama del grupo, vuelve a verificar y registra. Devuelve True si quedó hecho."""
    with p.candado():
        e = p.estado(); info = e["tomados"].get(tid) or fallo(f"{tid} no está tomado")
        if not pruebas: fallo("indica las pruebas: terminar ID -- comando")
        ruta, grupo = Path(info["ruta"]), rama_grupo(p, info["grupo"])
        reporte = sprint.leer(ruta / REPORTE).strip()

        def error(motivo):
            info["intentos"] += 1; p.guardar(e)
            p.anotar("Errores y bloqueos", f"- {tid} ({info['agente']}, intento {info['intentos']}): {motivo}")
            if info["intentos"] >= 3: p.marcar(tid, "🚧")
            print(f"{tid}: {motivo}"); return False

        ficha = p.datos()[1][tid]
        ids = [m.split("]")[0] for _, c in sprint.casillas(ficha, "Criterios de aceptación") for m in c.split("[")[1:]]
        faltan = [c for c in ids if f"[{c}]" not in reporte]
        if not reporte or faltan: return error(f"reporte sin evidencia de: {', '.join(faltan) or 'todo'}")
        previo = subprocess.run(pruebas, cwd=ruta, capture_output=True, text=True)
        if previo.returncode: return error(f"pruebas en rojo: {(previo.stdout + previo.stderr)[-300:].strip()}")
        git(ruta, "add", "-A")
        base = git(grupo, "rev-parse", "HEAD").stdout.strip()
        if git(ruta, "diff", "--cached", "--quiet", check=False).returncode:
            git(ruta, "commit", "-qm", f"wip {tid}")
        cambiados = git(ruta, "diff", "--name-only", f"{base}...HEAD").stdout.split()
        if not cambiados: return error("no hay cambios")
        if any(c.startswith("docs/") for c in cambiados): return error("el agente modificó docs/")
        if git(grupo, "merge", "--no-ff", "-qm", f"integra {tid}", f"ticket/{tid}", check=False).returncode:
            git(grupo, "merge", "--abort", check=False)
            return error("conflicto al integrar; actualizar la rama del ticket con la del grupo")
        post = subprocess.run(pruebas, cwd=grupo, capture_output=True, text=True)
        if post.returncode:
            git(grupo, "reset", "--hard", "-q", base)  # solo la rama temporal de integración
            return error("pruebas en rojo tras integrar con otros tickets")
        hoy = datetime.date.today().isoformat()
        titulo = next(t["titulo"] for t in p.datos()[0] if t["id"] == tid)
        cita = "\n".join(f"  {l}" for l in reporte.splitlines())
        p.anotar("Registro de desarrollo", f"### [{tid}] {titulo}\n- Agente: {info['agente']} · {hoy}\n"
                 f"- Implementación: {', '.join(cambiados)}\n"
                 f"- Evidencia: `{' '.join(pruebas)}` → exit 0 en la rama del ticket y en la del grupo\n"
                 f"- Reporte del agente:\n{cita}\n- Revisión: pendiente del usuario")
        p.anotar("Bitácora", f"- {hoy} · {tid} integrado por {info['agente']}")
        git(p.raiz, "worktree", "remove", "--force", str(ruta)); git(p.raiz, "branch", "-qD", f"ticket/{tid}")
        del e["tomados"][tid]; p.guardar(e); p.marcar(tid, "✅", casillas=True)
        print(f"{tid}: hecho"); return True

def liberar(p, tid):
    with p.candado():
        e = p.estado(); info = e["tomados"].pop(tid, None) or fallo(f"{tid} no está tomado")
        git(p.raiz, "worktree", "remove", "--force", info["ruta"], check=False)
        git(p.raiz, "branch", "-qD", f"ticket/{tid}", check=False)
        p.guardar(e); p.marcar(tid, "⬜")

def cerrar_grupo(p, g, aprobado, pruebas):
    ts = [t for t in p.datos()[0] if t["grupo"] == g]
    if not ts or any(t["estado"] != "hecho" for t in ts): fallo("el grupo no existe o tiene tickets sin terminar")
    if not aprobado:
        print(git(p.raiz, "diff", "--stat", f"HEAD...grupo/{g}").stdout + "Revisa y repite con --aprobado"); return
    with p.candado():
        sucios = git(p.raiz, "status", "--porcelain", "--", ".", ":(exclude)docs").stdout.strip()
        if sucios: fallo(f"hay cambios sin commit fuera de docs/:\n{sucios}")
        if git(p.raiz, "merge", "--squash", f"grupo/{g}", check=False).returncode:
            git(p.raiz, "reset", "--merge", check=False); fallo("conflicto al cerrar el grupo")
        if pruebas and subprocess.run(pruebas, cwd=p.raiz).returncode:
            git(p.raiz, "reset", "--merge"); fallo("pruebas en rojo; no se hizo commit")
        p.anotar("Bitácora", f"- {datetime.date.today()} · grupo {g} aprobado y cerrado")
        git(p.raiz, "add", "docs")
        git(p.raiz, "commit", "-qm", f"{g}: {', '.join(t['id'] for t in ts)}")
        git(p.raiz, "worktree", "remove", "--force", str(p.wt / f"grupo-{g}"), check=False)
        git(p.raiz, "branch", "-qD", f"grupo/{g}")
        e = p.estado(); e["cerrados"].append(g); p.guardar(e)
        print(f"{g}: cerrado con un commit")

def lanzar(p, nombres, maximo, pruebas, plantillas):
    malos = [n for n in nombres if n not in plantillas]
    if malos: fallo(f"agente desconocido: {', '.join(malos)}")
    lote = disponibles(p)[:maximo]
    if not lote: return print("No hay tickets disponibles")
    procesos = []
    for i, t in enumerate(lote):
        agente = nombres[i % len(nombres)]
        ruta = tomar(p, t["id"], agente)
        cmd = [x.replace("{prompt}", prompt(p, t["id"])) for x in plantillas[agente]]
        log = open(p.dir / f"{t['id']}.log", "w")
        try:
            procesos.append((t["id"], subprocess.Popen(cmd, cwd=ruta, stdout=log, stderr=subprocess.STDOUT)))
            print(f"{t['id']} → {agente}")
        except OSError as ex:
            print(f"{t['id']}: no se pudo lanzar {agente} ({ex})"); liberar(p, t["id"])
    for tid, proc in procesos:
        try: proc.wait(timeout=3600)
        except subprocess.TimeoutExpired: proc.kill()
        terminar(p, tid, pruebas)

def main():
    argv = sys.argv[1:]
    pruebas = []
    if "--" in argv:
        i = argv.index("--"); argv, pruebas = argv[:i], argv[i + 1:]
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("orden", choices=["disponibles", "lanzar", "tomar", "terminar", "liberar", "cerrar-grupo"])
    a.add_argument("id", nargs="?")
    a.add_argument("--proyecto", default=".")
    a.add_argument("--agente", default="manual")
    a.add_argument("--agentes", default="codex")
    a.add_argument("--max", type=int, default=2)
    a.add_argument("--aprobado", action="store_true")
    x = a.parse_args(argv)
    p = Proyecto(Path(x.proyecto).expanduser())
    if x.orden == "disponibles":
        for t in disponibles(p): print(t["id"], t["grupo"], t["titulo"])
    elif x.orden == "lanzar":
        propias = sprint.leer(p.dir / "agentes.json")
        lanzar(p, x.agentes.split(","), x.max, pruebas or fallo("indica las pruebas tras --"),
               {**AGENTES, **(json.loads(propias) if propias else {})})
    elif not x.id: fallo("falta el ID")
    elif x.orden == "tomar":
        ruta = tomar(p, x.id, x.agente); print(ruta); print(prompt(p, x.id))
    elif x.orden == "terminar": sys.exit(0 if terminar(p, x.id, pruebas) else 1)
    elif x.orden == "liberar": liberar(p, x.id)
    else: cerrar_grupo(p, x.id, x.aprobado, pruebas)

if __name__ == "__main__":
    main()
