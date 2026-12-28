"""Persistent RAG process in the project environment."""
import json
import sys
from main import Index, build_context

index = Index()
print("ready", flush=True)
for line in sys.stdin:
    try:
        data = build_context(index, json.loads(line))
    except Exception as exc:
        data = {"error": str(exc)}
    print(json.dumps(data), flush=True)
