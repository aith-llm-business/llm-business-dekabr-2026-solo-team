import json
from pathlib import Path

p = Path(__file__).parent
rows = [json.loads(l) for l in (p/'runs.jsonl').read_text().splitlines()]
assert len(set((r['model'],r['id']) for r in rows)) == len(rows) == 42
lines = ['# Результаты локального API', '', '[Время](timing.md) · [Стоимость](budget.md)', '',
         '|Модель|ID|Эталон|Ответ|Успех|Время, с|Вход|Выход|','|---|---|---|---|---|---|---|---|']
for r in rows:
    lines.append('|{model}|{id}|{expected}|{answer}|{ok}|{total_s:.3f}|{input_tokens}|{output_tokens}|'.format(**r))
(p/'results.md').write_text('\n'.join(lines)+'\n')
