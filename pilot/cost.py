"""USD per solved task. Rebuild from the complete benchmark log."""
import csv
import json
import math
from pathlib import Path

p = Path(__file__).parent
runs = [json.loads(line) for line in (p/'runs.jsonl').read_text().splitlines()]
power_price = .15
fixed = 1399/36 + 10 + 30 + .020*720*power_price
rent = 249 + 30
volume = 20*22
detail, summary, capacity, monthly = [], [], [], []
curves = {}
for size in ('0.5','1.5'):
    group = [r for r in runs if size+'B' in r['model']]
    assert len(group)==len({r['id'] for r in group})==21
    start = len(detail)
    for r in group:
        calls = r['calls']
        assert len(calls)==r['call_count']
        for k in ('input_tokens','output_tokens','cost_usd'):
            assert sum(c[k] for c in calls)==r[k]
        # Local MLX has no token billing or billed prompt cache.
        energy = .05*r['total_s']/3600*power_price
        detail.append(dict(model=size,id=r['id'],status=r['status'],calls=len(calls),
            tokens_in=r['input_tokens'],tokens_out=r['output_tokens'],cached_billed=0,
            api_usd=r['cost_usd'],search_usd=0,tools_usd=0,other_usd=0,
            proxy_usd=(r["input_tokens"]*.20+r["output_tokens"]*.60)/1e6,
            seconds=r['total_s'],energy_usd=energy,variable_usd=energy+r['cost_usd']))
    batch = detail[start:]
    n = sum(r['ok'] for r in group)
    total = sum(d['variable_usd'] for d in batch)
    a,b = [sum(d[k] for d in batch) for k in ('tokens_in','tokens_out')]
    summary.append(f'|{size}B|21|{n}|{a}|{b}|0|{total:.10f}|'+(f'{total/n:.10f}|' if n else 'н/д|'))
    if not n:
        continue
    variable = total/n
    t = sorted(r['total_s'] for r in group)[19]
    slots = math.floor(22*8*3600*.7/(3*t))
    cap = slots*n//21
    # Illustrative token pricing only. RAG is assumed to run on an existing workstation.
    proxy = (a*.20+b*.60)/1e6/n
    assert math.isclose(proxy*n, sum(d["proxy_usd"] for d in batch))
    threshold = math.floor(fixed/(proxy-variable))+1 if proxy>variable else None
    curves[size] = (proxy, variable, cap)
    capacity.append(f'|{size}B|{t:.6f}|{slots}|{cap}|{proxy:.8f}|{threshold}|{(fixed+variable*cap)*n*1e6/(cap*(a+3*b)):.4f}|')
    for v in (volume,10000,cap,cap+1):
        servers = math.ceil(v/cap)
        own = servers*fixed + variable*v
        cloud = servers*rent
        monthly.append(f'|{size}B|{v}|{servers}|{cloud:.3f}|{cloud/v:.6f}|{own:.3f}|{own/v:.6f}|{proxy*v:.4f}|')
with (p/'costs.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=detail[0],lineterminator='\n')
    w.writeheader()
    w.writerows(detail)
lines=['# Экономика по журналу запусков','', '[Методика, источники и ограничения](economics.md) · [Расходы по запросам](costs.csv). Все суммы в USD.',
       '', '|Qwen|Запуски|Решено|Вход|Выход|Списано API|Переменные за набор с энергией|За решение|',
       '|---|---|---|---|---|---|---|---|',*summary,'',
       '|Qwen|p95, с|Запусков на узел|Решений на узел|Условный API за решение|Порог без лимита мощности|Мин. цена входа за млн при полной загрузке¹|',
       '|---|---|---|---|---|---|---|',*capacity,'',
       '¹ При цене выхода втрое выше входа. Порог одного узла за пределами мощности недостижим.',
       '', '|Qwen|Решений/мес|Узлов|Аренда|Аренда за решение|Покупка за месяц|Свои за решение|Условный токенный API за месяц|',
       '|---|---|---|---|---|---|---|---|',*monthly]
(p/'budget.md').write_text('\n'.join(lines)+'\n')
