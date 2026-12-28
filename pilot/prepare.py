import json
import time
from pathlib import Path
from main import Index, build_context

idx = Index()
out = []
for key, query, _ in json.loads(Path('tests/cases.json').read_text()):
    start = time.perf_counter()
    ctx = build_context(idx, query)
    out.append(dict(id=key, context=ctx, rag_s=time.perf_counter()-start))
Path('pilot/contexts.json').write_text(json.dumps(out, ensure_ascii=False, indent=2))
