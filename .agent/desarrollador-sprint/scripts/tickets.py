#!/usr/bin/env python3
"""Coordina agentes sobre el backlog. Solo este script escribe el backlog y su documentación.
disponibles | lanzar --agentes codex,pi [--max N] -- PRUEBAS | tomar ID --agente X
terminar ID -- PRUEBAS | liberar ID | cerrar-grupo G --aprobado [-- PRUEBAS]
verificar-sprint --agente X -- PRUEBAS      (X puede ser 'pi:qwen4': agente:modelo)
relevar ID --agente X -- PRUEBAS   (otro agente continúa el mismo worktree)
lanzar admite --respaldo a,b: si un ticket falla o se atasca, pasa al siguiente"""
import argparse, contextlib, datetime, json, os, re, signal, subprocess, sys, time, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "sprint-planner/scripts"))
import sprint  # lector de backlog compartido con planeación

AGENTES = {"codex": ["codex", "exec", "--sandbox", "workspace-write", "{prompt}"],
           "opencode": ["opencode", "run", "{prompt}"],
           # pi usa el modelo local: sin --model cae en el proveedor por defecto (401)
           "pi": {"cmd": ["pi", "--model", "swift-local/{alias}", "-p", "{prompt}"], "local": True,
                  "modelo": "swift", "comprobar": "http://127.0.0.1:8082/v1/models"}}
REPORTE = ".ticket-reporte.md"

def fallo(m): sys.exit(f"BLOQUEADO: {m}")

def git(donde, *a, check=True):
    r = subprocess.run(["git", "-C", str(donde), *a], capture_output=True, text=True)
    if check and r.returncode: fallo(f"git {' '.join(a)}: {r.stderr.strip() or r.stdout.strip()}")
    return r

def vivo(pid):
    try: os.kill(pid, 0); return True
    except (OSError, TypeError): return False

def matar(proc):
    """Termina el agente y todos sus hijos."""
    for s in (signal.SIGTERM, signal.SIGKILL):
        try: os.killpg(proc.pid, s)
        except OSError: return
        try: proc.wait(timeout=10); return
        except subprocess.TimeoutExpired: pass

def actividad(ruta, registro):
    ultimo = registro.stat().st_mtime if registro.exists() else 0
    for base, dirs, nombres in os.walk(ruta):
        dirs[:] = [d for d in dirs if d not in {".git", "node_modules", ".venv", "venv", "target"}]
        for n in nombres:
            try: ultimo = max(ultimo, os.lstat(os.path.join(base, n)).st_mtime)
            except OSError: pass
    return ultimo

def esperar(proc, ruta, registro):
    """Espera al agente. Lo corta si no escribe nada (log ni archivos) o supera el máximo.
    Devuelve None o el motivo del corte. ORQ_INACTIVO y ORQ_MAXIMO en segundos."""
    inactivo, maximo = float(os.environ.get("ORQ_INACTIVO", 900)), float(os.environ.get("ORQ_MAXIMO", 3600))
    inicio = time.time()
    try:
        while proc.poll() is None:
            ahora = time.time()
            if ahora - max(inicio, actividad(ruta, registro)) > inactivo: matar(proc); return "atascado sin actividad"
            if ahora - inicio > maximo: matar(proc); return "superó el tiempo máximo"
            time.sleep(min(2, inactivo / 4))
    except BaseException:
        matar(proc); raise
    return None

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
        if f.exists() and (pid := sprint.leer(f).strip()).isdigit() and not vivo(int(pid)): f.unlink()
        try:
            fd = os.open(f, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError: fallo(f"otra operación en curso; si no la hay, borra {f}")
        os.write(fd, str(os.getpid()).encode()); os.close(fd)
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
    ficha = p.datos()[1][tid]
    texto = base.read_text(encoding="utf-8").format(id=tid, ficha=ficha, docs="\n".join(docs))
    return texto + TDD_REGLAS if es_tdd(ficha) else texto

TDD_REGLAS = """
TDD ESTRICTO en este ticket (sustituye la regla de implementar primero):
1. Escribe una prueba y ejecútala: debe FALLAR porque falta la función, no por un error de escritura.
2. Escribe el código mínimo que la pone en verde. Refactoriza solo en verde. Repite por criterio.
En el reporte añade una línea por criterio: ROJO [CA-n]: comando → fallo observado.
"""
ES_PRUEBA = re.compile(r"(^|/)(tests?|__tests__|e2e|fixtures)/|(^|/)(test_[^/]*|conftest)\.py$|(_test\.\w+|\.(test|spec)\.[jt]sx?)$")

def es_tdd(ficha):
    return bool(re.search(r"(?mi)^- TDD: *s[ií]", ficha or ""))

def pasan_sin_el_codigo(p, ruta, base, cambiados, pruebas):
    """Ejecuta las pruebas nuevas sobre el código anterior: si pasan, no comprueban el cambio."""
    tmp = p.wt / "tdd"
    git(p.raiz, "worktree", "add", "--detach", str(tmp), base)
    try:
        for c in cambiados:
            if ES_PRUEBA.search(c) and (ruta / c).is_file():
                (tmp / c).parent.mkdir(parents=True, exist_ok=True)
                (tmp / c).write_bytes((ruta / c).read_bytes())
        return subprocess.run(pruebas, cwd=tmp, capture_output=True).returncode == 0
    finally:
        git(p.raiz, "worktree", "remove", "--force", str(tmp), check=False)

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
        if not reporte or faltan:
            cola = sprint.leer(p.dir / f"{tid}.log").strip()[-200:]
            return error(f"reporte sin evidencia de: {', '.join(faltan) or 'todo'}" + (f" · fin del log: {cola!r}" if not reporte and cola else ""))
        if es_tdd(ficha) and (sin_rojo := [c for c in ids if f"ROJO [{c}]" not in reporte]):
            return error(f"ticket TDD sin línea ROJO para: {', '.join(sin_rojo)}")
        previo = subprocess.run(pruebas, cwd=ruta, capture_output=True, text=True)
        if previo.returncode: return error(f"pruebas en rojo: {(previo.stdout + previo.stderr)[-300:].strip()}")
        git(ruta, "add", "-A")
        base = git(grupo, "rev-parse", "HEAD").stdout.strip()
        if git(ruta, "diff", "--cached", "--quiet", check=False).returncode:
            git(ruta, "commit", "-qm", f"wip {tid}")
        cambiados = git(ruta, "diff", "--name-only", f"{base}...HEAD").stdout.split()
        if not cambiados: return error("no hay cambios")
        if any(c.startswith("docs/") for c in cambiados): return error("el agente modificó docs/")
        if es_tdd(ficha):
            if not any(ES_PRUEBA.search(c) for c in cambiados): return error("ticket TDD sin pruebas nuevas")
            if pasan_sin_el_codigo(p, ruta, base, cambiados, pruebas):
                return error("ticket TDD: las pruebas pasan sin el código nuevo")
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

def config(p):
    propias = sprint.leer(p.dir / "agentes.json")
    todo = dict(AGENTES)
    for n, v in (json.loads(propias) if propias else {}).items():
        base = todo.get(n, {})
        todo[n] = {**base, **v} if isinstance(v, dict) and isinstance(base, dict) else v
    return {n: v if isinstance(v, dict) else {"cmd": v} for n, v in todo.items()}

def servido(url):
    try:
        with urllib.request.urlopen(url, timeout=5) as r:
            return json.load(r)["data"][0]["id"]
    except Exception:
        return None

def preparar(p, nombre, plantillas):
    """'agente[:modelo]' → (comando, es_local). Arranca el servidor local solo si no sirve ese modelo."""
    base, _, modelo = nombre.partition(":")
    c = plantillas.get(base) or fallo(f"agente desconocido: {base}")
    modelo = modelo or c.get("modelo", "")
    alias = modelo
    if c.get("comprobar"):
        alias = servido(c["comprobar"])
        if alias != modelo:
            if c.get("preparar"):
                orden = [x.replace("{modelo}", modelo).replace("{raiz}", str(p.raiz)) for x in c["preparar"]]
                if subprocess.run(orden, stdin=subprocess.DEVNULL).returncode:
                    fallo(f"no se pudo arrancar el modelo '{modelo}'; arráncalo a mano y repite")
                alias = servido(c["comprobar"])
            elif ":" in nombre or not alias:
                fallo(f"el servidor no está sirviendo '{modelo}' (sirve: {alias}); arráncalo y repite")
        if not alias: fallo(f"el servidor local no responde en {c['comprobar']}")
    base_cmd = list(c["cmd"])
    if not modelo and "{modelo}" in base_cmd:  # sin modelo se usa el predeterminado de la herramienta
        i = base_cmd.index("{modelo}"); del base_cmd[i - 1:i + 1]
    cmd = [x.replace("{alias}", alias).replace("{modelo}", modelo) for x in base_cmd]
    return cmd, c.get("local", False)

def ejecutar(cmd, texto, cwd, registro):
    log = open(registro, "w")
    return subprocess.Popen([x.replace("{prompt}", texto) for x in cmd], cwd=cwd, start_new_session=True,
                            stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)

def verificar_sprint(p, nombre, pruebas, plantillas):
    ts = p.datos()[0]
    if any(t["estado"] != "hecho" for t in ts): fallo("quedan tickets sin terminar")
    abiertos = sorted({t["grupo"] for t in ts} - set(p.estado()["cerrados"]))
    if abiertos: fallo(f"grupos sin cerrar: {', '.join(abiertos)}")
    dod = re.findall(r"(?m)^- \[[ xX]\] *(DOD-\d+):", sprint.leer(p.backlog))
    if not dod: fallo("el backlog no tiene 'Definition of Done del sprint'; añádelo con sprint-planner")
    autores = set(re.findall(r"(?m)^- Agente: *(\S+)", sprint.leer(p.doc)))
    if nombre in autores or (":" not in nombre and any(a.split(":")[0] == nombre for a in autores)):
        fallo(f"el verificador debe ser distinto; implementaron: {', '.join(sorted(autores))}")
    if not pruebas: fallo("indica las pruebas tras --")
    cmd, _ = preparar(p, nombre, plantillas)
    ruta = p.wt / "verificacion"
    git(p.raiz, "worktree", "remove", "--force", str(ruta), check=False)  # restos de una ejecución cortada
    git(p.raiz, "worktree", "prune")
    git(p.raiz, "worktree", "add", "--detach", str(ruta), "HEAD")
    try:
        commit = git(p.raiz, "rev-parse", "--short", "HEAD").stdout.strip()
        suite = subprocess.run(pruebas, cwd=ruta, capture_output=True, text=True).returncode
        base = Path(__file__).resolve().parents[1] / "resources/prompt-verificacion.md"
        texto = base.read_text(encoding="utf-8").format(backlog=p.backlog, doc=p.doc, docs=p.raiz / "docs",
                                                        pruebas=" ".join(pruebas))
        proc = ejecutar(cmd, texto, ruta, p.dir / "verificacion.log")
        if motivo := esperar(proc, ruta, p.dir / "verificacion.log"): print(f"verificador: {motivo}")
        reporte = sprint.leer(ruta / REPORTE).strip()
        tocados = git(ruta, "status", "--porcelain", "--untracked-files=no").stdout.strip()
    finally:
        git(p.raiz, "worktree", "remove", "--force", str(ruta), check=False)
    res = {d: (re.search(rf"(?m)^\W*{d}\b\W*(PASA|FALLA|MANUAL)\b", reporte) or [None, "SIN RESPUESTA"])[1] for d in dod}
    if suite or "FALLA" in res.values(): veredicto = "NO CUMPLIDO"
    elif tocados or "SIN RESPUESTA" in res.values(): veredicto = "VERIFICACIÓN NO VÁLIDA"
    elif "MANUAL" in res.values(): veredicto = "PENDIENTE DE COMPROBACIÓN MANUAL"
    else: veredicto = "CUMPLIDO"
    with p.candado():
        t = sprint.leer(p.backlog)
        for d, r in res.items():
            marca = "x" if r == "PASA" and not tocados else " "
            t = re.sub(rf"(?m)^- \[[ xX]\] *{d}:", f"- [{marca}] {d}:", t)
        p.backlog.write_text(t, encoding="utf-8")
        cita = "\n".join(f"  {l}" for l in reporte.splitlines()) or "  (sin reporte)"
        p.anotar("Verificación final", f"### {datetime.date.today()} · {veredicto}\n- Verificador: {nombre} · commit {commit}\n"
                 f"- Suite `{' '.join(pruebas)}`: exit {suite}\n" + "".join(f"- {d}: {r}\n" for d, r in res.items())
                 + (f"- El verificador modificó archivos: {tocados}\n" if tocados else "") + f"- Reporte:\n{cita}")
    print(veredicto, *(f"{d}: {r}" for d, r in res.items()), sep="\n")
    return veredicto == "CUMPLIDO"

def correr_en(p, tid, agente, texto, plantillas, preparados):
    if agente not in preparados: preparados[agente] = preparar(p, agente, plantillas)
    info = p.estado()["tomados"][tid]
    proc = ejecutar(preparados[agente][0], texto, Path(info["ruta"]), p.dir / f"{tid}.log")
    e = p.estado(); e["tomados"][tid].update(agente=agente, pid=proc.pid); p.guardar(e)
    return proc

def relevar(p, tid, agente, pruebas, plantillas, preparados=None, proc=None):
    """Otro agente continúa el trabajo en el mismo worktree."""
    info = p.estado()["tomados"].get(tid) or fallo(f"{tid} no está tomado")
    pid = info.get("pid")
    if proc is None and pid and vivo(pid) and os.path.realpath(f"/proc/{pid}/cwd") == os.path.realpath(info["ruta"]):
        fallo(f"{tid}: el agente sigue trabajando (pid {pid}); detenlo antes de relevarlo")
    (Path(info["ruta"]) / REPORTE).unlink(missing_ok=True)
    with p.candado():
        e = p.estado(); e["tomados"][tid].setdefault("relevos", []).append(agente); p.guardar(e); p.marcar(tid, "⏳")
    nota = ("\nContinúas el trabajo que otro agente dejó a medias en esta carpeta. Revisa `git status` y `git log`, "
            "conserva lo correcto, corrige el resto y escribe tu propio reporte.\n")
    proc = correr_en(p, tid, agente, prompt(p, tid) + nota, plantillas, preparados if preparados is not None else {})
    print(f"{tid} → {agente} (relevo)")
    if motivo := esperar(proc, Path(info["ruta"]), p.dir / f"{tid}.log"): print(f"{tid}: {motivo}")
    return terminar(p, tid, pruebas)

def lanzar(p, nombres, maximo, pruebas, plantillas, respaldo=()):
    malos = [n for n in nombres if n.split(":")[0] not in plantillas]
    if malos: fallo(f"agente desconocido: {', '.join(malos)}")
    lote = disponibles(p)[:maximo]
    if not lote: return print("No hay tickets disponibles")
    procesos = []
    preparados, local_ocupado = {}, False
    for i, t in enumerate(lote):
        agente = nombres[i % len(nombres)]
        if plantillas[agente.split(":")[0]].get("local"):
            if local_ocupado:  # una GPU: un ticket local por tanda
                print(f"{t['id']}: espera a la siguiente tanda (modelo local ocupado)"); continue
            local_ocupado = True
        if agente not in preparados: preparados[agente] = preparar(p, agente, plantillas)
        ruta = tomar(p, t["id"], agente)
        try:
            proc = correr_en(p, t["id"], agente, prompt(p, t["id"]), plantillas, preparados)
            procesos.append((t["id"], agente, proc))
            print(f"{t['id']} → {agente}")
        except OSError as ex:
            print(f"{t['id']}: no se pudo lanzar {agente} ({ex})"); liberar(p, t["id"])
    try:
        for tid, agente, proc in procesos:
            motivo = esperar(proc, Path(p.estado()["tomados"][tid]["ruta"]), p.dir / f"{tid}.log")
            if motivo: print(f"{tid}: {agente} {motivo}")
            hecho = terminar(p, tid, pruebas)
            for otro in [r for r in respaldo if r != agente]:
                if hecho: break
                try: hecho = relevar(p, tid, otro, pruebas, plantillas, preparados, proc)
                except (SystemExit, OSError) as ex: print(f"{tid}: respaldo {otro} no disponible ({ex})")
    except BaseException:
        for _, _, proc in procesos:
            if proc.poll() is None: matar(proc)
        raise

def main():
    argv = sys.argv[1:]
    pruebas = []
    if "--" in argv:
        i = argv.index("--"); argv, pruebas = argv[:i], argv[i + 1:]
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("orden", choices=["disponibles", "lanzar", "tomar", "terminar", "liberar", "cerrar-grupo", "verificar-sprint", "relevar"])
    a.add_argument("id", nargs="?")
    a.add_argument("--proyecto", default=".")
    a.add_argument("--agente", default="manual")
    a.add_argument("--agentes", default="codex")
    a.add_argument("--max", type=int, default=2)
    a.add_argument("--respaldo", default="")
    a.add_argument("--aprobado", action="store_true")
    x = a.parse_args(argv)
    p = Proyecto(Path(x.proyecto).expanduser())
    if x.orden == "disponibles":
        for t in disponibles(p): print(t["id"], t["grupo"], t["titulo"])
    elif x.orden == "lanzar":
        lanzar(p, x.agentes.split(","), x.max, pruebas or fallo("indica las pruebas tras --"), config(p),
               [r for r in x.respaldo.split(",") if r])
    elif x.orden == "verificar-sprint": sys.exit(0 if verificar_sprint(p, x.agente, pruebas, config(p)) else 1)
    elif not x.id: fallo("falta el ID")
    elif x.orden == "tomar":
        ruta = tomar(p, x.id, x.agente); print(ruta); print(prompt(p, x.id))
    elif x.orden == "terminar": sys.exit(0 if terminar(p, x.id, pruebas) else 1)
    elif x.orden == "liberar": liberar(p, x.id)
    elif x.orden == "relevar": sys.exit(0 if relevar(p, x.id, x.agente, pruebas, config(p)) else 1)
    else: cerrar_grupo(p, x.id, x.aprobado, pruebas)

if __name__ == "__main__":
    main()
