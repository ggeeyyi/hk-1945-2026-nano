#!/bin/bash
# From project root on the compute node: ./gpu run 'bash stage0/catalog/check.sh'
set -u
out=stage0/catalog
export PYTHONDONTWRITEBYTECODE=1
export BLENDER_EXE="$(command -v blender)"
python3 .agents/skills/blender-core/scripts/run_in_blender.py --list > "$out/list.json" 2> "$out/list.stderr"
list_rc=$?
python3 .agents/skills/blender-core/scripts/run_in_blender.py --which > "$out/which.txt" 2> "$out/which.stderr"
which_rc=$?
printf 'BLENDER_EXE=%s\n--list=%d\n--which=%d\n' "$BLENDER_EXE" "$list_rc" "$which_rc" > "$out/exit-codes.txt"
python3 - <<'PY' > "$out/verification.json"
from pathlib import Path
import json, os, re

out = Path('stage0/catalog')
src = Path('vendor/blender-skills')
install = Path('.agents/skills')
package = json.loads((src / 'package.json').read_text())
catalog = json.loads((out / 'list.json').read_text())
exe = (out / 'which.txt').read_text().strip()
expected = {p.name for p in (src / 'skills').iterdir() if p.is_dir()}
links = {}
for link in sorted(install.iterdir()):
    dst = src / 'skills' / link.name
    same = link.is_symlink() and link.name in expected and link.resolve() == dst.resolve()
    text = (link / 'SKILL.md').read_text() if same else ''
    version = re.search(r'^  version: "?([\d.]+)', text, re.M)
    links[link.name] = dict(target=str(dst) if same else None,
                            readable=bool(text), version=version[1] if version else None)
tools = catalog['tools']
readable_tools = [name for name, skill in tools.items()
                  if skill in links and links[skill]['readable']
                  and (install / skill / 'scripts' / (name + '.py')).read_bytes()]
checks = dict(
    same_skills=set(links)==expected and len(links)==32,
    links_and_versions=all(r['readable'] and r['version']==package['version'] for r in links.values()),
    catalog=catalog['ok'] and len(readable_tools)==len(tools)==45,
    correct_path=bool(exe) and exe==os.environ['BLENDER_EXE'])
result = dict(package=package['name'], version=package['version'], source_dirs=len(expected),
              installed=len(links), tools=len(tools), readable_tool_files=len(readable_tools),
              blender_exe=exe, checks=checks, links=links)
print(json.dumps(result, indent=2))
raise SystemExit(0 if all(checks.values()) else 1)
PY
verification_rc=$?
printf 'verification=%d\n' "$verification_rc" >> "$out/exit-codes.txt"
cat "$out/exit-codes.txt"
head -n 14 "$out/verification.json"
exit "$((list_rc || which_rc || verification_rc))"
