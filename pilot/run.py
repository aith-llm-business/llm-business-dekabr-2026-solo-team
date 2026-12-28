"""Run with the MLX interpreter from project root."""
import subprocess
import json, threading, time, urllib.request
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from importlib.metadata import version
from mlx_lm import load, stream_generate
from mlx_lm.sample_utils import make_sampler

P = Path(__file__).resolve().parent
# Expected actions in original line order. Never passed to the model.
gold = dict(zip([k for k, *_ in json.loads((P.parent/'tests/cases.json').read_text())],
                'A B B C C C B B C ACA AAA B B D D D D E E BDB C'.split(), strict=True))
actions = dict(A='Подготовить строку КП', B='Запросить количество',
               C='Согласовать характеристики или артикул', D='Запросить корректное описание товара',
               E='Согласовать нехватку остатка')
prompt = """Classify each order line. Output ONLY uppercase letters in order, no spaces.
D = no matches or empty request
C = conflicting specifications, ambiguous matches or needs_review
B = identified item but quantity missing
E = quantity exceeds stock (convert meters to rolls first)
A = identified item with quantity and enough stock
Examples: exact quantity 5 stock 7 -> A. candidate quantity null -> B. ambiguous -> C. not_found -> D. exact quantity 9 stock 2 -> E."""
def compact(ctx):
    lines = []
    for i in ctx['items']:
        rows = [{k:v for k,v in c.items() if k in ('name','stock','pack','unit','sku','ma')} for c in i['candidates']]
        lines.append(dict(source=i['source'],status=i['status'],quantity=i['quantity'],matches=rows))
    return json.dumps(lines,ensure_ascii=False)+f"\nOutput {max(1,len(lines))} letters:"
cases = json.loads((P.parent/'tests/cases.json').read_text())


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        tokens = tokenizer.apply_chat_template(data, tokenize=True, add_generation_prompt=True)
        out = list(stream_generate(model, tokenizer, prompt=tokens, max_tokens=12,
                                   sampler=make_sampler(temp=0)))
        response = dict(answer=''.join(t.text for t in out).strip(),
                        input_tokens=len(tokens), output_tokens=out[-1].generation_tokens)
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps(response).encode())


def run():
    global model, tokenizer
    with subprocess.Popen([P.parent/'.venv/bin/python','-m','pilot.worker'], cwd=P.parent,
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as worker:
        assert worker.stdout.readline().strip() == "ready"
        try:
            benchmark(worker)
        finally:
            worker.stdin.close()


def benchmark(worker):
    global model, tokenizer
    with HTTPServer(('127.0.0.1', 0), Handler) as server, (P/'runs.jsonl').open('w') as f:
        url = f'http://127.0.0.1:{server.server_port}/classify'
        threading.Thread(target=server.serve_forever, daemon=True).start()
        for size in ['0.5','1.5']:
            path = P.parent/'.cache'/('q'+size)
            model, tokenizer = load(str(path))
            rev = (path/'.cache/huggingface/download/model.safetensors.metadata').read_text().splitlines()[0]
            for key, query, _ in cases:
                expected = gold[key]
                calls = []
                row = dict(model=f'mlx-community/Qwen2.5-{size}B-Instruct-4bit', revision=rev,
                           mlx_lm=version('mlx-lm'), id=key, expected=expected, ok=False,
                           status='error', calls=calls, cost_usd=0, answer='', input_tokens=None,
                           output_tokens=None, total_tokens=None, api_s=None)
                begin = time.perf_counter()
                try:
                    print(json.dumps(query), file=worker.stdin, flush=True)
                    ctx = json.loads(worker.stdout.readline())
                    if 'error' in ctx:
                        raise RuntimeError(ctx['error'])
                    row['rag_s'] = time.perf_counter()-begin
                    data = json.dumps([dict(role='system',content=prompt),
                                       dict(role='user',content=compact(ctx))]).encode()
                    call = dict(attempt=1, cost_usd=0)
                    calls.append(call)
                    start = time.perf_counter()
                    try:
                        with urllib.request.urlopen(url,data,timeout=120) as response:
                            result = json.load(response)
                        call.update(result)
                    finally:
                        row['api_s'] = call['duration_s'] = time.perf_counter()-start
                    ans = result['answer']
                    items = ctx['items'] or [dict(source='Пустая заявка')]
                    valid = len(ans)==len(items) and all(a in actions for a in ans)
                    notes = [i['source']+' — '+actions[a] for i,a in zip(items,ans)] if valid else ['Проверить вручную']
                    row.update(manager=notes, answer=ans, ok=ans==expected,
                               status='success' if ans==expected else 'wrong' if valid else 'invalid')
                    for name in ('input_tokens','output_tokens'):
                        row[name] = sum(c[name] for c in calls)
                    row['total_tokens'] = row['input_tokens'] + row['output_tokens']
                except Exception as exc:
                    row['error'] = str(exc)
                row['total_s'] = time.perf_counter()-begin
                row['call_count'] = len(calls)
                print(json.dumps(row,ensure_ascii=False),file=f,flush=True)
                print(size,key,row['status'],flush=True)
        server.shutdown()


if __name__ == '__main__':
    run()
