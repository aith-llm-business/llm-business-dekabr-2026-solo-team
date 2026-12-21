import pytest
from main import DEMO, Index, build_context, retrieve


@pytest.fixture(scope="module")
def index():
    return Index()


def test_demo(index):
    assert index.db.count() == 500
    items = build_context(index, DEMO)["items"]
    assert [i["quantity"] for i in items] == [300, 20, 200]
    assert [i["status"] for i in items] == ["exact", "ambiguous", "exact"]
    assert all(c["amps"] == 16 for c in items[1]["candidates"])
    assert items[2]["candidates"][0]["pack"] == 100
    updated = build_context(index, DEMO.replace("16 А", "АВ-16-2"))["items"]
    assert len(updated) == 3 and updated[1]["status"] == "exact"


def test_filters(index):
    for query in ["ВВГнг 3х2,5", "Кабель ВВГнг 3x2.5"]:
        assert [r["sku"] for r in retrieve(index, query)["candidates"]] == ["КБ-025"]
    assert not retrieve(index, "Гофра 999 мм")["candidates"]
    assert not retrieve(index, "XYZ-999")["candidates"]
    assert retrieve(index, "AUT-001")["status"] == "exact"


def test_semantics(index):
    result = retrieve(index, "Устройство для защиты сети от перегрузки")
    assert result["candidates"][0]["category"] == "AUT"
    assert not retrieve(index, "Холодильник двухкамерный")["candidates"]
