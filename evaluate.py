"""Проверка контекста без генерации ответа LLM."""
import json
from pathlib import Path
from main import Index, build_context

ROOT = Path(__file__).resolve().parent
LIMITS = {"exact": (1,1), "candidate": (1,1), "ambiguous": (2,5),
          "needs_review": (1,5), "low_similarity": (0,0), "not_found": (0,0)}


def check(item, expected):
    status, fields, *amount = expected
    rows = item["candidates"]
    low, high = LIMITS[status]
    qty, unit = amount or [None, None]
    return (item["status"] == status and low <= len(rows) <= high
            and len({row["sku"] for row in rows}) == len(rows)
            and (item["quantity"], item["unit"]) == (qty, unit)
            and all(all(row.get(k) == v for k, v in fields.items()) for row in rows))


def describe(spec):
    status, fields, *amount = spec
    values = ", ".join(f"{k}={v}" for k, v in fields.items())
    return " ".join([status, values, *map(str, amount)]).strip()


def hit_at_5(items, specs):
    hits = []
    for i, (status, fields, *_) in enumerate(specs):
        if LIMITS[status][0] == 0:
            continue
        candidates = items[i]["candidates"] if i < len(items) else []
        hits.append(any(all(row.get(k) == v for k, v in fields.items())
                        for row in candidates[:5]))
    return hits


def score(values):
    if not values:
        return "—"
    return f"{sum(values)}/{len(values)} ({sum(values)/len(values):.1%})".replace(".", ",")


def main():
    index = Index()
    cases = json.loads((ROOT / "tests/cases.json").read_text())
    lines = []
    outcomes = []
    hits = []
    for key, query, specs in cases:
        context = build_context(index, query)
        items = context["items"]
        ok = (context["request"] == query and len(items) == len(specs)
              and all(check(i, s) for i, s in zip(items, specs)))
        outcomes.append(ok)
        local = hit_at_5(items, specs)
        hits.extend(local)
        actual = "<br>".join(i["status"] + " " + ", ".join(
            r["sku"] for r in i["candidates"]) for i in items) or "Нет строк"
        target = "<br>".join(map(describe, specs)) or "Нет строк"
        text = query.replace("\n", "<br>") or "Пустая строка"
        mark = "Да" if ok else "**Нет**"
        lines.append(f"| {key} | {text} | {target} | {actual} | {mark} | {score(local)} |")
        if not ok:
            print(key, target, actual)
    summary = f"Полностью корректные заявки — {score(outcomes)}. Hit Rate@5 — {score(hits)}."
    print(summary)
    header = f"""# Проверка сборки контекста

{summary} Источник — [синтетический каталог](../data/products.csv). Т — типичные заявки, С — сложные, П — пограничные.

## Методика

Основная метрика — доля полностью корректных заявок. Делим число заявок, прошедших все проверки эталона, на число заявок в наборе. У каждой заявки одинаковый вес. Для подготовки КП достаточно одной неверной строки, чтобы менеджеру пришлось перепроверить результат. Поэтому в оценку входят также пустые запросы, отсутствие товара и неоднозначность.

Дополнительная метрика Hit Rate@5 показывает, как часто хотя бы один из первых пяти кандидатов удовлетворяет всем полям эталона. Делим число таких позиций на число позиций, для которых ожидается товар. Сопоставляем позиции по порядку, пропуск считаем промахом. Включаем и точный поиск по коду, и векторный поиск. Статус, заказанное количество и лишние кандидаты не влияют на попадание. Прочерк означает отсутствие положительных позиций. В П07 учитываются только две известные позиции.

Оценивается контекст до генерации ответа. Это регрессионный набор из синтетических примеров. С03 и П03 использовались при настройке порога, поэтому замер не даёт независимой оценки на новых заявках.

## Условия успеха

Входной текст должен сохраниться. Число и порядок позиций должны совпасть с эталоном. Для каждой позиции проверяются статус, количество и единица запроса (если не заданы, оба поля пусты). Все кандидаты должны иметь разные артикулы и удовлетворять всем указанным условиям. Порядок равноценных кандидатов не важен.

- **exact** — одна запись по артикулу. **candidate** — одна запись по характеристикам.
- **ambiguous** — от двух до пяти вариантов без окончательного выбора.
- **needs_review** — от одного до пяти кандидатов для ручной проверки. В П08 запрошено сечение 1,5 вместо 2,5 по артикулу.
- **not_found** и **low_similarity** — ноль кандидатов. Первый статус означает отсутствие записи, второй — слабое сходство.
- В П05 и П06 товар сохраняется с фактическим остатком. Проверка не требует расчёта заказа.

## Результаты

| ID | Вход | Эталон и проверяемые поля | Фактическая выдача | Пройдено | Hit Rate@5 |
|---|---|---|---|---|---|
"""
    (ROOT / "tests/results.md").write_text(header + "\n".join(lines) + "\n")
    return int(not all(outcomes))


if __name__ == "__main__":
    raise SystemExit(main())
