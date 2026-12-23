#!/usr/bin/env python3
"""Check SKILL.md frontmatter: name, description length, duplicates. Run from anywhere."""
import collections, pathlib, re, sys

MAX_DESC = 1024
root = pathlib.Path(__file__).resolve().parent.parent
errors, names = [], collections.defaultdict(list)

for f in sorted(root.glob("plugins/**/SKILL.md")):
    rel = f.relative_to(root)
    m = re.match(r"---\r?\n(.*?)\r?\n---", f.read_text(encoding="utf-8-sig"), re.S)
    if not m:
        errors.append(f"{rel}: missing frontmatter")
        continue
    fields = dict(re.findall(r"(?m)^(\w+):[ \t]*([^\r\n]*)", m.group(1)))
    name, desc = fields.get("name", ""), fields.get("description", "").strip('"')
    if not name or not desc:
        errors.append(f"{rel}: name and description are required")
        continue
    names[name].append(str(rel))
    if len(desc) > MAX_DESC:
        errors.append(f"{rel}: description is {len(desc)} chars (max {MAX_DESC})")
    # Top-level skills must be named after their folder; nested modules need not be.
    if len(rel.parts) == 5 and name != f.parent.name:
        errors.append(f"{rel}: name '{name}' differs from folder '{f.parent.name}'")

errors += [f"duplicate name '{n}': {', '.join(p)}" for n, p in names.items() if len(p) > 1]
print("\n".join(errors) or f"OK: {sum(map(len, names.values()))} skills")
sys.exit(1 if errors else 0)
