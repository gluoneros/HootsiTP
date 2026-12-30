#!/usr/bin/env python3
"""controles PROYECTO [--red] | reprobar PROYECTO [--aprobado] [--red]"""
import datetime, json, re, shlex, shutil, subprocess, sys
from pathlib import Path

SECRETO = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----|AKIA[0-9A-Z]{16}|\bsk-[A-Za-z0-9_-]{20,}|\bgh[pousr]_[A-Za-z0-9]{30,}"
                     r"|(?i:(?:api_?key|secret|token|passw(?:or)?d|_PASS)\b[^\n=:]{0,20}(?:=|:-?)\s*['\"]?)(?![\$<{(])[A-Za-z0-9_\-!@#%+/]{8,}['\"}]")
SENSIBLE = re.compile(r"(^|/)(\.env(\.(local|prod|production))?|id_rsa|id_ed25519|credentials\.json)$|\.(pem|p12|key)$")

def git(raiz, *a):
    return subprocess.run(["git", "-C", str(raiz), *a], capture_output=True, text=True, errors="ignore").stdout

def secretos(raiz, archivos):
    actuales = []
    for a in archivos:
        p = raiz / a
        if p.is_file() and not p.is_symlink() and p.stat().st_size < 1_000_000:
            actuales += [f"{a}:{n}" for n, l in enumerate(p.read_text(errors="ignore").splitlines(), 1) if SECRETO.search(l)]
    historia, commit, archivo = set(), "", ""
    proc = subprocess.Popen(["git", "-C", str(raiz), "log", "--all", "-p", "-U0", "--no-color", "--format=commit %h"],
                            stdout=subprocess.PIPE, text=True, errors="ignore")
    for l in proc.stdout:
        if l.startswith("commit "): commit = l.split()[1]
        elif l.startswith("+++ "): archivo = l[6:].strip()
        elif l.startswith("+") and SECRETO.search(l): historia.add(f"{commit} {archivo}")
    proc.wait()
    return actuales, sorted(historia)

def dependencias(raiz, archivos, red):
    """(nombre, estado, detalle) por cada manifiesto."""
    out = []
    for a in archivos:
        p, n = raiz / a, Path(a).name
        if n == "package-lock.json": cmd = ["npm", "audit", "--package-lock-only", "--json"]
        elif n == "Cargo.lock": cmd = ["cargo", "audit", "--file", n]
        elif re.fullmatch(r"requirements[\w.-]*\.txt", n): cmd = ["pip-audit", "-r", n, "--no-deps", "--disable-pip"]
        elif n in {"uv.lock", "poetry.lock", "pnpm-lock.yaml", "yarn.lock", "go.sum"}:
            out.append((a, "NO EJECUTADO", "sin auditor configurado para este archivo")); continue
        else: continue
        herramienta = "cargo-audit" if cmd[0] == "cargo" else cmd[0]
        if not red: out.append((a, "NO EJECUTADO", "falta permiso de red (--red)")); continue
        if not shutil.which(herramienta): out.append((a, "NO EJECUTADO", f"{herramienta} no está instalado")); continue
        r = subprocess.run(cmd, cwd=p.parent, capture_output=True, text=True, timeout=600)
        texto = (r.stdout + r.stderr).strip()
        if r.returncode == 0: out.append((a, "OK", "sin avisos conocidos"))
        elif re.search(r'(?i)vulnerabilit|RUSTSEC|GHSA|PYSEC|CVE-', texto) and not re.search(r'"error"\s*:|(?m:^ERROR)', texto):
            try: detalle = json.dumps(json.loads(r.stdout)["metadata"]["vulnerabilities"])
            except Exception: detalle = " / ".join(texto.splitlines()[:8])
            out.append((a, "HALLAZGOS", detalle))
        else: out.append((a, "NO EJECUTADO", "la herramienta falló: " + (texto.splitlines() or ["sin salida"])[-1][:200]))
    if not out: out.append(("dependencias", "NO EJECUTADO", "no se encontró ningún lockfile ni requirements"))
    return out

def controles(raiz, red):
    archivos = git(raiz, "ls-files").splitlines()
    if not archivos: sys.exit("No es un repositorio git con archivos")
    actuales, historia = secretos(raiz, archivos)
    sensibles = [a for a in archivos if SENSIBLE.search(a)]
    # Excepciones aprobadas por el usuario: "clave — razón" (p. ej. "ddd9174 run.sh — rotado el 2027-01-03")
    f = raiz / "docs/seguridad-excepciones.txt"
    exentos = {l.split(" — ")[0].strip() for l in f.read_text(encoding="utf-8").splitlines() if " — " in l} if f.is_file() else set()
    actuales = [x for x in actuales if x not in exentos]
    historia = [x for x in historia if x not in exentos]
    res = [("archivos sensibles versionados", "HALLAZGOS" if sensibles else "OK", ", ".join(sensibles)),
           ("posibles secretos actuales", "HALLAZGOS" if actuales else "OK", ", ".join(actuales[:20])),
           ("posibles secretos en el historial", "HALLAZGOS" if historia else "OK", ", ".join(historia[:20]))]
    res += dependencias(raiz, archivos, red)
    informe = raiz / "docs/seguridad-controles.md"
    informe.parent.mkdir(exist_ok=True)
    previo = informe.read_text(encoding="utf-8") if informe.is_file() else "# Controles de seguridad\n"
    tabla = "\n".join(f"| {a} | {b} | {c.replace('|', '/') or '-'} |" for a, b, c in res)
    informe.write_text(f"{previo}\n## {datetime.datetime.now():%Y-%m-%d %H:%M} · commit {git(raiz, 'rev-parse', '--short', 'HEAD').strip()}\n"
                       f"| Control | Estado | Detalle (sin valores) |\n|--|--|--|\n{tabla}\n", encoding="utf-8")
    for a, b, c in res: print(f"{b:13} {a}" + (f": {c}" if c else ""))
    return res

def reprobar(raiz, aprobado, red):
    registro = raiz / "docs/seguridad.md"
    if not registro.is_file(): sys.exit("No existe docs/seguridad.md")
    texto = registro.read_text(encoding="utf-8")
    fichas = {m[1]: m[0] for m in re.finditer(r"(?ms)^### +(SEC-\d+).*?(?=^##|\Z)", texto)}
    filas = re.findall(r"(?m)^\| *(SEC-\d+) *\|.*\| *([^|]+?) *\|$", texto)
    plan = [(i, e, (m := re.search(r"(?m)^- Comprobación: *`(.+)`", fichas.get(i, ""))) and m[1])
            for i, e in filas if not e.startswith("Aceptado")]
    if not aprobado:
        print(*[f"{i}: {c or 'sin comando (manual)'}" for i, _, c in plan], sep="\n")
        print("Revisa los comandos y repite con --aprobado"); return 0
    abiertos, lineas = [], []
    for i, estado, cmd in plan:
        if not cmd:
            lineas.append(f"- {i}: sin comando, sigue '{estado}'"); 
            if estado != "Corregido": abiertos.append(i)
            continue
        try: codigo = subprocess.run(shlex.split(cmd), cwd=raiz, capture_output=True, timeout=900).returncode
        except (OSError, subprocess.TimeoutExpired): codigo = None
        nuevo = "Corregido" if codigo == 0 else ("Abierto" if codigo is not None else "Por validar")
        texto = re.sub(rf"(?m)^(\| *{i} *\|.*\| *)[^|\n]+?( *\|)$", rf"\g<1>{nuevo}\2", texto)
        lineas.append(f"- {i}: `{cmd}` → exit {codigo} → {nuevo}" + (" (reaparecido)" if estado == "Corregido" and codigo else ""))
        if nuevo != "Corregido": abiertos.append(i)
    registro.write_text(texto.rstrip() + f"\n\n## Repetición {datetime.date.today()} · commit {git(raiz, 'rev-parse', '--short', 'HEAD').strip()}\n"
                        + "\n".join(lineas) + "\n", encoding="utf-8")
    malos = [a for a, b, _ in controles(raiz, red) if b != "OK"]
    print(*lineas, sep="\n")
    print(f"Sin resolver: {', '.join(abiertos) or 'ninguno'} · controles con hallazgos o sin ejecutar: {', '.join(malos) or 'ninguno'}")
    return 1 if abiertos or malos else 0

if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in {"controles", "reprobar"}: sys.exit(__doc__)
    raiz, red = Path(sys.argv[2]).expanduser().resolve(), "--red" in sys.argv
    if sys.argv[1] == "reprobar": sys.exit(reprobar(raiz, "--aprobado" in sys.argv, red))
    sys.exit(1 if any(b == "HALLAZGOS" for _, b, _ in controles(raiz, red)) else 0)
