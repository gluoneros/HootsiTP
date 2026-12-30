#!/usr/bin/env python3
"""mapa | retomar | revisar  PROYECTO. Lee las tablas y fichas de docs/backlog-sprint*.md."""
import re, sys
from pathlib import Path

ID = r"S\d{3}-[A-Z]+\d+"
ESTADOS = {"⬜": "pendiente", "⏳": "progreso", "🚧": "bloqueado", "🚫": "bloqueado", "✅": "hecho"}
CAMPOS = ["Historia o requisito", "Cambio", "Archivos", "Interfaces", "Criterios de aceptación", "Pasos", "Verificación"]
INI, FIN = "<!-- mapa:inicio -->", "<!-- mapa:fin -->"

def leer(p):
    return p.read_text(encoding="utf-8") if p.is_file() else ""

def tickets(texto):
    """Filas de cualquier tabla cuyo primer campo sea un ID, según los nombres de su cabecera."""
    out, cab, grupo = [], [], ""
    for linea in texto.splitlines():
        g = re.match(r"^###? +\[?(S\d{3}-G\d+)\]?", linea)
        if g: grupo = g[1]
        if not linea.startswith("|"):
            cab = []; continue
        c = [x.strip() for x in linea.strip().strip("|").split("|")]
        if c[0] == "ID": cab = c
        elif cab and re.fullmatch(ID, c[0]):
            f = dict(zip(cab, c))
            dep = f.get("Dependencias", f.get("Deps", ""))
            out.append(dict(id=c[0], titulo=c[1], grupo=grupo, sp=f.get("SP", ""),
                            dep=re.findall(ID, dep),
                            estado=ESTADOS.get(f.get("Estado", "")[:1], "?")))
    return out

def fichas(texto):
    return {m[1]: m[0] for m in re.finditer(rf"(?ms)^### +\[({ID})\].*?(?=^##|^---|\Z)", texto)}

def casillas(ficha, campo):
    m = re.search(rf"(?ms)^- {campo}:(.*?)(?=^- \S|\Z)", ficha)
    return re.findall(r"(?m)^\s+- \[( |x|X)\] *(.*)$", m[1]) if m else []

def backlogs(raiz):
    return sorted((raiz / "docs").glob("backlog-sprint*.md"))

def activo(raiz):
    n = re.search(r"(?m)^Activo: *(\d{3})", leer(raiz / "docs/sprints.md"))
    if n:
        return raiz / f"docs/backlog-sprint{n[1]}.md"
    b = backlogs(raiz)
    return b[-1] if b else None

def siguiente(ts, fs):
    hechos = {t["id"] for t in ts if t["estado"] == "hecho"}
    for estado in ("progreso", "pendiente"):
        for t in ts:
            if t["estado"] == estado and set(t["dep"]) <= hechos:
                paso = next((p for m, p in casillas(fs.get(t["id"], ""), "Pasos") if m == " "), "verificar y registrar")
                return f"{t['id']} {t['titulo']} → {paso}"
    return "Sprint completado" if ts and len(hechos) == len(ts) else "Nada disponible: revisar bloqueos"

def mapa(texto):
    ts, fs = tickets(texto), fichas(texto)
    sp = lambda lista: sum(int(t["sp"]) for t in lista if t["sp"].isdigit())
    hechos = [t for t in ts if t["estado"] == "hecho"]
    lineas = [INI, "## Mapa de progreso", f"**{len(hechos)}/{len(ts)} tickets · {sp(hechos)}/{sp(ts)} SP**", ""]
    for g in dict.fromkeys(t["grupo"] for t in ts):
        del_g = [t for t in ts if t["grupo"] == g]
        n = sum(t["estado"] == "hecho" for t in del_g)
        barra = "█" * round(8 * n / len(del_g))
        lineas.append(f"- {g or 'Sin grupo'} `{barra:░<8}` {n}/{len(del_g)}")
    bloq = ", ".join(t["id"] for t in ts if t["estado"] == "bloqueado") or "ninguno"
    lineas += ["", f"**Siguiente acción:** {siguiente(ts, fs)}", f"**Bloqueados:** {bloq}", FIN]
    return "\n".join(lineas)

def escribir_mapa(p):
    texto = leer(p)
    nuevo = mapa(texto)
    if INI in texto:
        texto = re.sub(rf"(?s){re.escape(INI)}.*?{re.escape(FIN)}", lambda _: nuevo, texto)
    else:
        cabeza, _, resto = texto.partition("\n")
        texto = f"{cabeza}\n\n{nuevo}\n{resto}"
    p.write_text(texto, encoding="utf-8")

def revisar(raiz):
    err, todos = [], {}
    for p in backlogs(raiz):
        texto = leer(p)
        n = re.search(r"sprint(\d{3})", p.name)
        if not n:
            err.append(f"{p.name}: el nombre debe ser backlog-sprintNNN.md"); continue
        ts, fs = tickets(texto), fichas(texto)
        doc = leer(raiz / f"docs/documentacion-backlog-sprint{n[1]}.md")
        if not doc: err.append(f"falta documentacion-backlog-sprint{n[1]}.md")
        if not ts: err.append(f"{p.name}: sin tickets")
        for t in ts:
            i = t["id"]
            if i in todos: err.append(f"{i}: ID duplicado"); continue
            todos[i] = t
            if not i.startswith(f"S{n[1]}-"): err.append(f"{i}: no corresponde a {p.name}")
            if t["sp"] not in {"1", "2", "3", "5", "8"}: err.append(f"{i}: SP debe ser 1, 2, 3, 5 u 8")
            if t["estado"] == "?": err.append(f"{i}: estado no reconocido")
            if not t["grupo"]: err.append(f"{i}: fuera de un grupo")
            f = fs.get(i)
            if not f:
                err.append(f"{i}: sin ficha"); continue
            err += [f"{i}: falta '{c}'" for c in CAMPOS if not re.search(rf"(?m)^- {c}:", f)]
            pasos, cas = casillas(f, "Pasos"), casillas(f, "Criterios de aceptación")
            if len(pasos) < 2: err.append(f"{i}: necesita al menos 2 pasos")
            if not cas: err.append(f"{i}: sin criterios de aceptación")
            if not re.search(r"(?m)^- Verificación:.*→ *\S", f): err.append(f"{i}: verificación sin resultado esperado")
            if t["estado"] == "hecho":
                if any(m == " " for m, _ in pasos + cas): err.append(f"{i}: completado con casillas sin marcar")
                entrada = fichas(doc).get(i, "")
                if "Evidencia:" not in entrada: err.append(f"{i}: completado sin evidencia registrada")
            if t["estado"] == "bloqueado" and i not in doc: err.append(f"{i}: bloqueo sin explicar en la documentación")
        dod = re.findall(r"(?m)^- \[[ xX]\] *DOD-\d+:(.*)$", texto.partition("## Definition of Done del sprint")[2])
        if not dod: err.append(f"{p.name}: falta 'Definition of Done del sprint' con puntos DOD-n")
        elif any("→" not in d for d in dod): err.append(f"{p.name}: hay un DOD sin forma de comprobarlo (→)")
        cap = re.search(r"Capacidad Planificada:\*{0,2} *(\d+)", texto)
        total = sum(int(t["sp"]) for t in ts if t["sp"].isdigit() and "-BUG" not in t["id"])
        if not cap: err.append(f"{p.name}: falta 'Capacidad Planificada: N'")
        elif total > int(cap[1]): err.append(f"{p.name}: {total} SP superan la capacidad {cap[1]}")
        for m in sorted(set(re.findall(r"\bTBD\b|\[N\]|\[(?:Descripci|Nombre|Criterio|YYYY|ruta|Componente)[^\]]*\]", texto))):
            err.append(f"{p.name}: sin rellenar: {m}")
    orden = list(todos)
    for i, t in todos.items():
        for d in t["dep"]:
            if d not in todos: err.append(f"{i}: depende de {d}, que no existe")
            elif orden.index(d) >= orden.index(i): err.append(f"{i}: va antes que su dependencia {d}")
    planeado = "".join(leer(p) for p in backlogs(raiz)) + leer(raiz / "docs/sprints.md")
    for b in re.findall(r"(?ms)^## +HU-\d{3}.*?(?=^## |\Z)", leer(raiz / "docs/historias_usuario.md")):
        hu = re.search(r"HU-\d{3}", b)[0]
        if re.search(r"(?m)^- Prioridad: *Must", b) and not re.search(r"(?m)^- Situación: *Existente", b) and hu not in planeado:
            err.append(f"{hu}: historia Must sin ticket ni nota en 'Sin planificar'")
    for pm in sorted((raiz / "docs").glob("postmortem-sprint*.md")):
        m = re.search(r"(?ms)^## Ajustes críticos\n(.*?)(?=^## |\Z)", leer(pm))
        n = re.search(r"sprint(\d{3})", pm.name)[1]
        posteriores = [b for b in backlogs(raiz) if re.search(r"sprint(\d{3})", b.name)[1] > n]
        if m and posteriores:
            donde = "".join(leer(b) for b in posteriores) + leer(raiz / "docs/sprints.md")
            err += [f"{a}: ajuste crítico del postmortem {n} sin recoger"
                    for a in re.findall(r"(?m)^\| *(A\d{3}-\d+)", m[1]) if not re.search(rf"{a}(?!\d)", donde)]
    donde = "".join(leer(b) for b in backlogs(raiz)) + leer(raiz / "docs/sprints.md")
    for sec, sev in re.findall(r"(?m)^\| *(SEC-\d+) *\| *(Crítica|Alta) *\|.*\| *(?:Abierto|Por validar) *\|$", leer(raiz / "docs/seguridad.md")):
        if not re.search(rf"{sec}(?!\d)", donde): err.append(f"{sec}: hallazgo de severidad {sev} sin ticket ni nota en 'Sin planificar'")
    return err or ([] if todos else ["no hay docs/backlog-sprint*.md"])

if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in {"mapa", "retomar", "revisar"}:
        sys.exit("Uso: sprint.py mapa|retomar|revisar PROYECTO")
    orden, raiz = sys.argv[1], Path(sys.argv[2]).expanduser()
    if orden == "revisar":
        e = revisar(raiz)
        print("\n".join(e) if e else "OK: backlog coherente")
        sys.exit(1 if e else 0)
    p = activo(raiz)
    if not p or not p.is_file():
        sys.exit("No hay backlog activo")
    if orden == "mapa":
        escribir_mapa(p)
    print(p.name, mapa(leer(p)), sep="\n")
