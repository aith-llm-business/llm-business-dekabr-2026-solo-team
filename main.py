import json
import re
import sys

from indexer import Index

DEMO = "Нужны 300 м кабеля КБ-025, 20 автоматов 16 А и 200 м гофры ГФ-20. Пришлите цены и наличие."
SKU = re.compile(r"\b[a-zа-яё]{2,8}-\d+(?:-\d+)*\b", re.I)
QUANTITY = re.compile(r"(?<![\w.,])(\d+)\s*(шт(?:ук[аи]?)?|метр(?:а|ов)?|м)\b", re.I)


def normalize(text):
    text = re.sub(r"(?<=\d),(?=\d)", ".", text.lower())
    text = re.sub(r"(?<=\d)\s*[х×x]\s*(?=\d)", "x", text)
    return text.replace("шнайдер", "schneider").replace("ё", "е")


def constraints(text):
    f = {}
    for term, category in [("кабель-канал", "CHN"), ("автомат", "AUT"), ("узо", "RCD"),
                           ("гофр", "GOF"), ("розет", "SOC"), ("кабел", "CAB"),
                           ("ввг", "CAB"), ("выключател", "SW")]:
        if term in text:
            f["category"] = category
            break
    if f.get("category") == "CAB":
        if m := re.search(r"(\d+)x(\d+(?:\.\d+)?)", text):
            f.update(cores=int(m[1]), section=float(m[2]))
        if m := re.search(r"ввгнг(?:-ls)?|пвс|nym", text):
            f["kind"] = {"ввгнг": "ВВГнг", "ввгнг-ls": "ВВГнг-LS"}.get(m[0], m[0].upper())
    if m := re.search(r"(\d+)\s*(?:[аa]|ампер[а-я]*)\b", text):
        f["amps"] = int(m[1])
    if m := re.search(r"\b([bcсв])(\d+)\b", text):
        f.update(curve=m[1].translate(str.maketrans("св", "cb")).upper(), amps=int(m[2]))
    if m := re.search(r"(\d+)\s*p\b", text):
        f["poles"] = int(m[1])
    if m := re.search(r"(\d+)\s*мм\b", text):
        if f.get("category") == "GOF":
            f["diameter"] = int(m[1])
    if "schneider" in text:
        f["brand"] = "Schneider"
    if "iek" in text:
        f["brand"] = "IEK"
    if "бел" in text and "розет" in text:
        f["color"] = "белый"
    if "двойн" in text and "розет" in text:
        f["count"] = 2
    return f


def retrieve(index, line):
    text = normalize(line)
    qty = QUANTITY.search(text)
    item = {"source": line, "quantity": None, "unit": None}
    if qty:
        item.update(quantity=int(qty[1]), unit="м" if qty[2].startswith("м") else "шт")
        text = QUANTITY.sub("", text)
    elif m := re.match(r"(\d+)\s+автомат", text):
        item.update(quantity=int(m[1]), unit="шт")
        text = text[m.end(1):]
    text = text.strip(" —-.,")
    if sku := SKU.search(text):
        code = sku[0].upper()
        rows = index.db.get(ids=[code])["metadatas"]
        return dict(item, filters={"sku": code}, candidates=rows,
                    status="exact" if rows else "not_found")
    filters = constraints(text)
    rows = index.search(text if filters else line, filters) if text else []
    if not filters and rows and rows[0]["similarity"] < 0.875:
        return dict(item, filters={}, candidates=[], status="low_similarity",
                    best_similarity=rows[0]["similarity"])
    if not rows:
        status = "not_found"
    elif not filters:
        status = "needs_review"
    else:
        status = "ambiguous" if len(rows) > 1 else "candidate"
    return dict(item, filters=filters, candidates=rows, status=status)


def build_context(index, request):
    body = re.sub(r"^Нужны\s+|\. Пришлите цены и наличие\.$", "", request.strip(), flags=re.I)
    lines = re.split(r"[\n;]|,\s+(?=\d)|\s+и\s+(?=\d+\s+(?:м|шт)\b)", body)
    return {"request": request, "currency": "RUB", "items": [
        retrieve(index, re.sub(r"^\d+[.)]\s+", "", line.strip()))
        for line in lines if line.strip()]}


if __name__ == "__main__":
    print(json.dumps(build_context(Index(), " ".join(sys.argv[1:]) or DEMO),
                     ensure_ascii=False, indent=2))
