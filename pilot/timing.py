from pathlib import Path
import json
import math

p = Path(__file__).parent
rows = [json.loads(line) for line in (p/'runs.jsonl').read_text().splitlines()]
ids = {k for k, *_ in json.loads((p.parent/'tests/cases.json').read_text())}
metrics = {'total_s':'Время, с','input_tokens':'Входные токены','output_tokens':'Выходные токены','total_tokens':'Всего токенов'}
out = ['# Время и токены полного запуска', '',
       'Один запрос проходит поиск E5 и ChromaDB, упаковку контекста, локальный HTTP-вызов MLX и подготовку подсказки. Единый таймер perf_counter охватывает также обмен с процессом поиска. Загрузка моделей до приёма заявок исключена. Повторов и параллельных запросов нет. Токены относятся к генеративной модели, включая шаблон чата. Поиск локальный и входит во время. Плата за вызов локального API равна $0. Инфраструктура и сценарные цены учтены отдельно в [расчёте](budget.md).',
       '', 'Для каждого показателя сортируем все измеренные значения, включая ошибочные ответы. Выбираем элемент с номером ceil(p × n), начиная с единицы. Сумму токенов считаем внутри каждого запуска. При n = 21 это позиции 11, 19 и 20. p95 задаёт второе по величине наблюдение. Всего один запуск выше этой позиции, поэтому оценка чувствительна к составу выборки и прогреву. Для прогноза под нагрузкой нужны повторные серии на большем наборе.', '']
for size in ['0.5','1.5']:
    group = [r for r in rows if size+'B' in r['model']]
    assert len(group)==len({r['id'] for r in group})
    missing = ids - {r['id'] for r in group}
    for r in group:
        assert r['call_count']==len(r['calls'])
        if r['total_tokens'] is not None:
            for field in ('input_tokens','output_tokens','cost_usd'):
                assert r[field]==sum(c[field] for c in r['calls'])
            assert r['total_tokens']==r['input_tokens']+r['output_tokens']
            assert r['total_s']>=r['rag_s']+r['api_s']
    out += [f'## Qwen {size}B', '', f'Запусков {len(group)}, вызовов {sum(r["call_count"] for r in group)}.', '',
            '| За запуск | p50 | p90 | p95 |','|---|---:|---:|---:|']
    for field,label in metrics.items():
        x=sorted(r[field] for r in group if r.get(field) is not None)
        values=[str(round(x[math.ceil(q*len(x))-1],4)) if x else '—' for q in (.5,.9,.95)]
        out.append('|'+label+'|'+'|'.join(values)+'|')
    out.append('')
    for status,label in [('success','Успех'),('wrong','Неверное решение'),('invalid','Нарушение формата'),('error','Техническая ошибка')]:
        keys=[r['id'] for r in group if r['status']==status]
        out.append(f'- {label} ({len(keys)}) — '+(', '.join(keys) or 'нет'))
    missing.update(r['id'] for r in group if any(r.get(k) is None for k in metrics))
    out += ['- Пропуски — '+(', '.join(sorted(missing)) or 'нет'),'']
(p/'timing.md').write_text('\n'.join(out).rstrip()+'\n')
