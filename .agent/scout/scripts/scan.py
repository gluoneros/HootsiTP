#!/usr/bin/env python3
"""Inventario de solo lectura de un proyecto. No ejecuta código del proyecto. Uso: scan.py CARPETA"""
import collections, json, os, re, subprocess, sys
from pathlib import Path

IGNORAR = {".git", "node_modules", "target", ".venv", "venv", "__pycache__", "dist", "build",
           ".next", "vendor", ".agent", ".claude", ".codex", ".opencode", ".pi"}
CODIGO = {".py": "Python", ".rs": "Rust", ".ts": "TypeScript", ".tsx": "TypeScript", ".js": "JavaScript",
          ".jsx": "JavaScript", ".go": "Go", ".java": "Java", ".c": "C", ".cpp": "C++", ".cs": "C#",
          ".php": "PHP", ".rb": "Ruby", ".swift": "Swift", ".kt": "Kotlin", ".sh": "Shell"}
MANIFIESTOS = {"package.json", "pyproject.toml", "requirements.txt", "Cargo.toml", "go.mod", "pom.xml",
               "composer.json", "Gemfile"}
LOCKS = {"package-lock.json", "pnpm-lock.yaml", "yarn.lock", "uv.lock", "poetry.lock", "Cargo.lock", "go.sum"}
CATEGORIAS = {
    "docs_idea": r"(^|/)(idea|vision|mvp|prd|spec|alcance|scope)[^/]*\.md$",
    "docs_arquitectura": r"(^|/)(arquitectura|architecture|design|adr|stack)[^/]*(\.md$|/)",
    "docs_plan": r"(^|/)(backlog|roadmap|plan|tasks|todo)[^/]*\.md$",
    "readme": r"^readme(\.\w+)?$",
    "pruebas": r"(^|/)(tests?|__tests__|spec)/|(^|/)test_[^/]+\.py$|_test\.(py|go|rs)$|\.(test|spec)\.[jt]sx?$",
    "ci": r"^\.github/workflows/|(^|/)\.gitlab-ci\.yml$",
    "despliegue": r"(^|/)(dockerfile|docker-compose[^/]*\.ya?ml|compose\.ya?ml|fly\.toml|vercel\.json|netlify\.toml|procfile)$|\.service$",
    "seguridad": r"(^|/)(security\.md|\.gitleaks\.toml|dependabot\.ya?ml)$|(^|/)(seguridad|security|threat)[^/]*\.md$",
}
SENSIBLE = r"(^|/)(\.env(\.(local|prod|production))?|id_rsa|id_ed25519|credentials\.json)$|\.(pem|p12|key)$"

def git(raiz, *a):
    try:
        r = subprocess.run(["git", "-c", "core.fsmonitor=false", "-C", str(raiz), *a],
                           capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout.strip() if r.returncode == 0 else None

def escanear(raiz):
    archivos = []
    for base, dirs, nombres in os.walk(raiz):
        dirs[:] = sorted(d for d in dirs if d not in IGNORAR)
        archivos += [(Path(base) / n).relative_to(raiz).as_posix() for n in nombres]
    lenguajes, lineas, pendientes = collections.Counter(), 0, 0
    for a in archivos:
        lang = CODIGO.get(Path(a).suffix.lower())
        p = raiz / a
        if lang and not p.is_symlink() and p.stat().st_size < 1_000_000:
            texto = p.read_text(errors="ignore")
            lenguajes[lang] += 1
            lineas += texto.count("\n")
            pendientes += len(re.findall(r"\b(TODO|FIXME|HACK)\b", texto))
    res = {"carpeta": str(raiz), "archivos": len(archivos), "lenguajes": dict(lenguajes),
           "lineas_codigo": lineas, "todos_en_codigo": pendientes,
           "manifiestos": [a for a in archivos if Path(a).name in MANIFIESTOS],
           "lockfiles": [a for a in archivos if Path(a).name in LOCKS]}
    for nombre, patron in CATEGORIAS.items():
        hallados = [a for a in archivos if re.search(patron, a, re.I)]
        res[nombre] = {"total": len(hallados), "ejemplos": hallados[:8]}
    es_git = (raiz / ".git").exists()
    rastreados = (git(raiz, "ls-files") or "").splitlines() if es_git else []
    cambios = git(raiz, "status", "--porcelain") if es_git else None
    res["git"] = {"repo": es_git, "commits": git(raiz, "rev-list", "--count", "HEAD") if es_git else None,
                  "ultimo_commit": git(raiz, "log", "-1", "--format=%cs %s") if es_git else None,
                  "sin_commit": None if cambios is None else len(cambios.splitlines())}
    res["alertas"] = ([f"sensible versionado en git: {a}" for a in rastreados if re.search(SENSIBLE, a, re.I)]
                      + [f"sensible en disco (revisar .gitignore): {a}" for a in archivos
                         if re.search(SENSIBLE, a, re.I) and a not in rastreados])
    return res

if __name__ == "__main__":
    if len(sys.argv) != 2 or not Path(sys.argv[1]).expanduser().is_dir():
        sys.exit("Uso: scan.py CARPETA (debe existir)")
    print(json.dumps(escanear(Path(sys.argv[1]).expanduser().resolve()), indent=1, ensure_ascii=False))
