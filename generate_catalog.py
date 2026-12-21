"""Детерминированный учебный каталог. Все артикулы и цены вымышлены."""
import csv
from itertools import product
from pathlib import Path

CATALOG = Path(__file__).parent / "data/products.csv"


def generate():
    rows = []

    counters = {}

    def add(prefix, name, description, sku=None, unit="шт", pack=1, **attrs):
        i = len(rows)
        counters[prefix] = counters.get(prefix, 0) + 1
        rows.append(dict(sku=sku or f"{prefix}-{counters[prefix]:03}", category=prefix,
                         name=name, description=description, unit=unit, pack=pack,
                         price=50 + i*37 % 1900, stock=500 if sku else (i*17+500) % 601, **attrs))

    for kind, cores, section in product(["ВВГнг", "ВВГнг-LS", "ПВС", "NYM"], range(2, 7), [1.5, 2.5, 4., 6., 10.]):
        sku = "КБ-025" if (kind, cores, section) == ("ВВГнг", 3, 2.5) else None
        add("CAB", f"Кабель {kind} {cores}x{section:g}", "Провод для подключения электрооборудования",
            sku, "м", kind=kind, cores=cores, section=section)
    for brand, amps, poles, curve in product(["Schneider", "IEK"], [6, 10, 16, 20, 25, 32, 40, 50, 63, 80], range(1, 5), "BC"):
        sku = "АВ-16-2" if (brand, amps, poles, curve) == ("Schneider", 16, 2, "C") else None
        add("AUT", f"Автоматический выключатель {brand} {curve}{amps} {poles}P",
            f"Автомат на {amps} ампер для защиты сети от перегрузки и короткого замыкания",
            sku, amps=amps, poles=poles, curve=curve, brand=brand)
    for prefix, item in [("SOC", "Розетка"), ("SW", "Выключатель")]:
        for color, count, series in product(["белый", "чёрный", "серый", "бежевый", "зелёный"], [1, 2], range(1, 5)):
            design = ("одинарная" if count == 1 else "двойная") if prefix == "SOC" else f"клавиш {count}"
            add(prefix, f"{item} {design}, цвет {color}, серия {series}",
                "Подключение бытовых приборов" if prefix == "SOC" else "Управление освещением",
                color=color, count=count)
    for dia, material, density in product([16, 20, 25, 32, 40], ["ПВХ", "ПНД"], ["лёгкая", "тяжёлая"]):
        sku = "ГФ-20" if (dia, material, density) == (20, "ПВХ", "лёгкая") else None
        add("GOF", f"Гофра {dia} мм {material} {density}", "Труба гофрированная для защиты кабеля",
            sku, "бухта", 100, diameter=dia)
    for amps, ma, poles in product([16, 25, 32, 40, 63], [10, 30, 100, 300], [2, 4]):
        add("RCD", f"УЗО {amps} А {ma} мА {poles}P", "Отключение при утечке тока", amps=amps, poles=poles, ma=ma)
    for prefix, name, desc, sizes in [
        ("BOX", "Коробка распределительная", "Соединение проводов", ["60x60", "80x80", "100x100", "120x120", "150x150"]),
        ("PAN", "Щит", "Монтаж модульной аппаратуры", ["6 модулей", "12 модулей", "18 модулей", "24 модуля", "36 модулей"]),
        ("TER", "Клемма", "Соединение жил", ["2 контакта", "3 контакта", "4 контакта", "5 контактов", "6 контактов"]),
        ("CHN", "Кабель-канал", "Прокладка проводов", ["10x10", "15x10", "20x10", "25x16", "40x25"])]:
        for size, series in product(sizes, range(1, 6)):
            add(prefix, f"{name} {size} серия {series}", desc)
    return rows


if __name__ == "__main__":
    rows = generate()
    CATALOG.parent.mkdir(exist_ok=True)
    with CATALOG.open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, dict.fromkeys(k for r in rows for k in r), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
