"""Checks the documents against the repository and the built program: links, commands and options."""
import re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "build" / "polyblood"
SKIP = {".toolchain", "build", "dist", "licenses", ".worktrees", "target"}
bad, commands, links = [], set(), 0
for doc in sorted(p for p in ROOT.rglob("*.md") if not SKIP & set(p.relative_to(ROOT).parts)):
    text, name = doc.read_text(), doc.relative_to(ROOT)
    for target in re.findall(r"\]\(([^)\s]+)\)", text):
        links += 1
        if not re.match(r"https?:|mailto:|#", target) and not (doc.parent / target.split("#")[0]).exists():
            bad.append(f"{name}: broken link {target}")
    for path in re.findall(r"`((?:core|net|app|tests|scripts|docs|examples|experiments|benchmarks)/[\w./-]+)`", text):
        if not (ROOT / path).exists():
            bad.append(f"{name}: no such path {path}")
    for block in re.findall(r"```(?:sh|console)\n(.*?)```", text, re.S):
        for line in block.replace("\\\n", " ").splitlines():
            m = re.match(r"\s*\$?\s*(?:build/)?polyblood\s+(.*)", line)
            if m:
                commands.add((str(name), m.group(1).split(" #")[0].split("|")[0].split(">")[0].strip()))
helps = {}
for name, line in sorted(commands):
    words = line.split()
    sub = [w for w in words[:2] if re.fullmatch(r"[a-z]+", w)]
    if sub[:1] and sub[0] not in ("markets", "events", "estimate", "schema"):
        sub = sub[:1]
    key = tuple(sub)
    if key not in helps:
        r = subprocess.run([BIN, *sub, "--help"], capture_output=True, text=True)
        helps[key] = r.stdout if r.returncode == 0 else None
    if helps[key] is None:
        bad.append(f"{name}: unknown command: polyblood {line}")
        continue
    for flag in re.findall(r"(?<!\S)--?[a-z][a-z-]*", line):
        if not re.search(rf"(?<![\w-]){re.escape(flag)}(?![\w-])", helps[key]):
            bad.append(f"{name}: {flag} is not an option of polyblood {' '.join(sub)}")
print("\n".join(bad) or f"{links} links and {len(commands)} documented commands are valid")
sys.exit(bool(bad))
