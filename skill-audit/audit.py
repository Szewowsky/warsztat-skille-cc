#!/usr/bin/env python3
"""skill-audit — higiena autorskich plikow SKILL.md (globalny, przenosny).

Skanuje skille bieżacego projektu (.claude/skills, .agents/skills,
plugins/*/skills) i raportuje naruszenia dobrych praktyk dla pola `description`:
dlugosc, cross-ref do innych skilli, CLI/paid-boilerplate, trzecia osoba, komplet
frontmatter (name + description) oraz bajt-identycznosc kopii miedzy scope'ami.

Zero zaleznosci (tylko stdlib), zeby dzialal w kazdym projekcie. Uruchom z
korzenia projektu:  python3 ~/.claude/skills/skill-audit/audit.py [--path .]
"""
from __future__ import annotations
import argparse
import glob
import os
import re
import sys

DESC_RECOMMENDED_MIN = 200  # feedback Krisa: zbyt krotki opis = slaby routing
DESC_RECOMMENDED_MAX = 300
DESC_HARD_MAX = 1024  # limit frontmatter Anthropic

BOILERPLATE = [
    r"\bdry-run\b", r"--confirm", r"\bonly spend\b", r"per-call consent",
    r"\bpaid (?:call|lock|protocol)\b", r"triple-lock",
    r"operate the (?:repo|dev)?\s*cli", r"[A-Z_]*ALLOW_PAID",
]
NON_THIRD_PERSON = [r"\bI (?:can|help|will|operate)\b", r"\byou can use this to\b"]


def frontmatter(md: str) -> str | None:
    if not md.startswith("---"):
        return None
    nl = md.find("\n")
    end = md.find("\n---", nl)
    if nl == -1 or end == -1:
        return None
    return md[nl + 1:end]


def field(fm: str, key: str) -> str | None:
    lines = fm.split("\n")
    for i, ln in enumerate(lines):
        m = re.match(rf"^{re.escape(key)}:\s*(.*)$", ln)
        if not m:
            continue
        inline = m.group(1).strip()
        if re.fullmatch(r"[>|][-+]?", inline):  # blok zwijany
            parts = []
            for cont in lines[i + 1:]:
                if re.match(r"^\s+\S", cont) or cont.strip() == "":
                    parts.append(cont.strip())
                else:
                    break
            return re.sub(r"\s+", " ", " ".join(parts)).strip()
        return inline.strip("\"'").strip()
    return None


def scopes(root: str) -> list[str]:
    out = [s for s in (".claude/skills", ".agents/skills") if os.path.isdir(os.path.join(root, s))]
    for p in sorted(glob.glob(os.path.join(root, "plugins", "*", "skills"))):
        out.append(os.path.relpath(p, root))
    return out


def collect(root: str):
    recs = []
    for sc in scopes(root):
        base = os.path.join(root, sc)
        for name in sorted(os.listdir(base)):
            f = os.path.join(base, name, "SKILL.md")
            if not os.path.isfile(f):
                continue
            md = open(f, encoding="utf-8").read()
            fm = frontmatter(md)
            recs.append({
                "scope": sc, "name": name, "file": f, "md": md,
                "frontName": field(fm, "name") if fm else None,
                "desc": field(fm, "description") if fm else None,
            })
    return recs


def cross_refs(desc: str, self_name: str, names) -> list[str]:
    hits = []
    for n in names:
        if n == self_name:
            continue
        if re.search(rf"\b{re.escape(n)}\b", desc):
            hits.append(n)
    return hits


def audit(rec, names) -> list[tuple[str, str]]:
    out = []
    if not rec["frontName"]:
        out.append(("error", "frontmatter: brak `name`"))
    elif rec["frontName"] != rec["name"]:
        out.append(("error", f'name "{rec["frontName"]}" != katalog "{rec["name"]}"'))
    d = rec["desc"]
    if d is None:
        out.append(("error", "frontmatter: brak `description`"))
        return out
    n = len(d)
    if n > DESC_HARD_MAX:
        out.append(("error", f"description {n} zn. > twardy limit {DESC_HARD_MAX}"))
    elif n > DESC_RECOMMENDED_MAX:
        out.append(("warn", f"description {n} zn. > zalecane {DESC_RECOMMENDED_MAX}"))
    elif n < DESC_RECOMMENDED_MIN:
        out.append(("warn", f"description {n} zn. < zalecane min {DESC_RECOMMENDED_MIN}"))
    xr = cross_refs(d, rec["name"], names)
    if xr:
        out.append(("warn", "cross-ref w opisie: " + ", ".join(xr)))
    if re.search(r"\bNOT for\b", d, re.I):
        out.append(("warn", 'routing "NOT for" w opisie (-> cialo SKILL.md)'))
    if any(re.search(p, d, re.I) for p in BOILERPLATE):
        out.append(("warn", "CLI/paid-boilerplate w opisie (-> cialo / globalna regula)"))
    if any(re.search(p, d, re.I) for p in NON_THIRD_PERSON):
        out.append(("warn", "opis nie w trzeciej osobie"))
    return out


def sync_violations(root: str, sibling: str | None = None) -> list[str]:
    # (scope-label, absolutna sciezka scope'u); sibling repo (np. dystrybucyjne
    # thumbforge-skills) wchodzi do porownania z labelka <sibling>/..., zeby
    # drift kanon vs dystrybucja wychodzil w audycie, nie u testera.
    scope_dirs = [(sc, os.path.join(root, sc)) for sc in scopes(root)]
    if sibling:
        sib = os.path.abspath(sibling)
        for sc in scopes(sib):
            scope_dirs.append((f"{os.path.basename(sib)}:{sc}", os.path.join(sib, sc)))
    by_name: dict[str, list[tuple[str, str]]] = {}
    for label, base_dir in scope_dirs:
        if not os.path.isdir(base_dir):
            continue
        for name in os.listdir(base_dir):
            if os.path.isfile(os.path.join(base_dir, name, "SKILL.md")):
                by_name.setdefault(name, []).append((label, base_dir))
    out = []
    for name, scs in by_name.items():
        if len(scs) < 2:
            continue
        base = open(os.path.join(scs[0][1], name, "SKILL.md"), encoding="utf-8").read()
        for label, base_dir in scs[1:]:
            o = open(os.path.join(base_dir, name, "SKILL.md"), encoding="utf-8").read()
            if o != base:
                out.append(f"{name}: rozni sie miedzy {scs[0][0]} a {label}")
    return sorted(out)


def selftest() -> int:
    import shutil
    import tempfile
    tmp = tempfile.mkdtemp(prefix="skill-audit-selftest-")
    try:
        def write_skill(base, name, desc):
            d = os.path.join(base, name)
            os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, "SKILL.md"), "w", encoding="utf-8") as f:
                f.write(f"---\nname: {name}\ndescription: {desc}\n---\nbody\n")

        root = os.path.join(tmp, "repo")
        sib = os.path.join(tmp, "sibling")
        ok_desc = ("Generuje raport z audytu skilli na potrzeby samotestu. " * 5)[:250]
        write_skill(os.path.join(root, ".claude", "skills"), "dobry", ok_desc)
        write_skill(os.path.join(root, ".claude", "skills"), "krotki", "Za krotki opis.")
        write_skill(os.path.join(root, ".claude", "skills"), "drift", ok_desc)
        write_skill(os.path.join(sib, "plugins", "x", "skills"), "drift", ok_desc + " INNA KOPIA")

        recs = collect(root)
        names = sorted({r["name"] for r in recs})
        by_name = {r["name"]: audit(r, names) for r in recs}
        assert by_name["dobry"] == [], by_name["dobry"]
        assert any("min" in msg for _, msg in by_name["krotki"]), by_name["krotki"]
        assert sync_violations(root) == []
        sync = sync_violations(root, sib)
        assert len(sync) == 1 and sync[0].startswith("drift:"), sync
        print("selftest OK (3 skille fixture: min-length warn + sibling drift)")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--path", default=".", help="korzen projektu (domyslnie cwd)")
    ap.add_argument("--sibling", default=None,
                    help="korzen sibling repo (np. ../thumbforge-skills) do sync-checku")
    ap.add_argument("--selftest", action="store_true", help="samotest na fixture w tmp")
    args = ap.parse_args()
    if args.selftest:
        return selftest()
    root = os.path.abspath(args.path)

    recs = collect(root)
    if not recs:
        print(f"skill-audit: brak skilli w {root} (.claude/skills, .agents/skills, plugins/*/skills)")
        return 0
    names = sorted({r["name"] for r in recs})
    errors = warns = 0

    print(f"skill-audit — {root}\n")
    for sc in scopes(root):
        print(f"== {sc} ==")
        total = 0
        for r in [x for x in recs if x["scope"] == sc]:
            n = len(r["desc"]) if r["desc"] else 0
            total += n
            f = audit(r, names)
            errors += sum(1 for lv, _ in f if lv == "error")
            warns += sum(1 for lv, _ in f if lv == "warn")
            tag = "OK " if not f else ("ERR" if any(lv == "error" for lv, _ in f) else "warn")
            print(f"  [{tag}] {r['name']:<22} {n:>4} zn.")
            for lv, msg in f:
                print(f"        - {lv}: {msg}")
        print(f"  suma opisow: {total} zn.\n")

    sync = sync_violations(root, args.sibling)
    if sync:
        print("== sync miedzy scope'ami ==")
        for s in sync:
            print(f"  - {s}")
        print("")

    print(f"Podsumowanie: {errors} bledow, {warns} ostrzezen, {len(sync)} niesync.")
    return 1 if errors + warns + len(sync) else 0


if __name__ == "__main__":
    sys.exit(main())
