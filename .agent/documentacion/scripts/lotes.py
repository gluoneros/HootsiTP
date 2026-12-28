#!/usr/bin/env python3
"""Divide el código en lotes que quepan en el contexto del modelo. Solo lectura."""
import argparse, os, re
from pathlib import Path

PERFILES = {"pequeno": 4000, "mediano": 12000, "grande": 30000}  # tokens aprox. por lote
IGNORAR = {".git", "node_modules", "target", ".venv", "venv", "__pycache__", "dist", "build",
           ".next", "vendor", ".agent", ".claude", ".codex", ".opencode", ".pi", "docs"}
EXT = {".py", ".rs", ".ts", ".tsx", ".js", ".jsx", ".go", ".java", ".c", ".h", ".cpp", ".cs",
       ".php", ".rb", ".swift", ".kt", ".sh", ".sql", ".toml", ".yaml", ".yml"}
OTROS = {"package.json", "requirements.txt", "go.mod", "Dockerfile", "Makefile"}
SECRETOS = re.compile(r"(^\.env|credentials|secrets?\.|id_rsa|id_ed25519|\.(pem|key|p12)$)", re.I)
GENERADOS = re.compile(r"(lock\.json|-lock\.yaml|\.lock$|\.min\.js$)")

def lotes(raiz, limite):
    piezas, omitidos = [], []
    for base, dirs, nombres in os.walk(raiz):
        dirs[:] = sorted(d for d in dirs if d not in IGNORAR)
        for n in sorted(nombres):
            p = Path(base) / n
            rel = p.relative_to(raiz).as_posix()
            if (p.suffix not in EXT and n not in OTROS) or GENERADOS.search(n):
                continue
            if SECRETOS.search(n) or p.is_symlink() or p.stat().st_size > 1_000_000:
                omitidos.append(rel); continue
            lineas = p.read_text(errors="ignore").splitlines()
            ini, tam = 1, 0
            for i, linea in enumerate(lineas, 1):
                t = len(linea) // 4 + 1
                if tam and tam + t > limite:
                    piezas.append((f"{rel}:{ini}-{i-1}", tam)); ini, tam = i, 0
                tam += t
            if tam:
                piezas.append((rel if ini == 1 else f"{rel}:{ini}-{len(lineas)}", tam))
    grupos, actual, total = [], [], 0
    for nombre, t in piezas:
        if actual and total + t > limite:
            grupos.append((actual, total)); actual, total = [], 0
        actual.append(nombre); total += t
    if actual:
        grupos.append((actual, total))
    return grupos, omitidos

if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("carpeta")
    g = a.add_mutually_exclusive_group()
    g.add_argument("--perfil", choices=PERFILES, default="pequeno")
    g.add_argument("--tokens", type=int, help="tokens por lote")
    x = a.parse_args()
    raiz = Path(x.carpeta).expanduser().resolve()
    if not raiz.is_dir():
        a.error("la carpeta no existe")
    grupos, omitidos = lotes(raiz, x.tokens or PERFILES[x.perfil])
    print(f"{len(grupos)} lotes")
    for i, (archivos, total) in enumerate(grupos, 1):
        print(f"\n## Lote {i:02d} (~{total} tokens)")
        print("\n".join(f"- [ ] {f}" for f in archivos))
    if omitidos:
        print("\n## Omitidos (secretos o demasiado grandes)\n" + "\n".join(f"- {f}" for f in omitidos))
