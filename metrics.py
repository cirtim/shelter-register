"""Static metrics for explicit declarations in domain.py. Run with radon installed."""

import ast, itertools, hashlib
from pathlib import Path
from radon.complexity import cc_visit

src = Path("domain.py").read_text(encoding="utf8")
print("domain.py    SHA256", hashlib.sha256(src.encode()).hexdigest()[:16])
print("Class              WMC   DIT   NOA   NOM  LCOM1")
depth = {}
for c in ast.parse(src).body:
    if not isinstance(c, ast.ClassDef):
        continue
    methods = [m for m in c.body if isinstance(m, ast.FunctionDef)]
    attrs = {f.target.id for f in c.body if isinstance(f, ast.AnnAssign)}
    uses = []
    for m in methods:
        fields = {
            x.attr
            for x in ast.walk(m)
            if isinstance(x, ast.Attribute)
            and isinstance(x.value, ast.Name)
            and x.value.id == "self"
        }
        if m.name == "__init__":
            attrs.update(fields)
        uses.append(fields)
    lcom = max(0, sum(-1 if a & b else 1 for a, b in itertools.combinations(uses, 2)))
    depth[c.name] = max([depth.get(x.id, 0) + 1 for x in c.bases] or [0])
    wmc = sum(cc_visit(ast.unparse(m))[0].complexity for m in methods)
    print(f"{c.name:16}{wmc:6}{depth[c.name]:6}{len(attrs):6}{len(methods):6}{lcom:7}")
