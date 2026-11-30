"""Тесты ключевой логики без базы данных и сети. Все данные здесь синтетические."""
import asyncio
import json
from pathlib import Path

import pandas as pd
import pytest

from src.api.handlers.intent_handlers import IntentHandlers
from src.core.base.utils import Utils
from src.core.ml.submodules.cic_model import ConfigurableIntentClassifier
from src.core.services.envreader import EnvReader
from src.core.storage.postgresdb import PostgresStorage

BACKEND = Path(__file__).resolve().parents[1]
SETTINGS = json.loads((BACKEND / "src/core/ml/assets/settings.json").read_text(encoding="utf-8"))
DATASET = json.loads((BACKEND / "src/core/ml/assets/dataset.json").read_text(encoding="utf-8"))


def make_model(path: Path) -> ConfigurableIntentClassifier:
    return ConfigurableIntentClassifier(
        model_path=str(path),
        intent_mapping=SETTINGS["procurement_intents"],
        correction_dictionary=SETTINGS["correction_dict"],
        entity_patterns=SETTINGS["entity_patterns"],
        model_config=SETTINGS["ml_config"],
        levenshtein_threshold=SETTINGS["levenshtein_threshold"],
    )


@pytest.fixture(scope="module")
def handlers() -> IntentHandlers:
    return IntentHandlers(
        storage=None,
        logger=None,
        env_reader={"AEAPISETTINGS_HANDLER_TEXT_PATH": str(BACKEND / "src/assets/texts.json")},
    )


@pytest.mark.parametrize(
    ("text", "amount"),
    [
        ("создай контракт сумма 50000 рублей", "50000"),
        ("создай контракт сумма 500 тысяч", "500000"),
        ("создай кс сумма 300 тыс руб", "300000"),
        ("создай контракт сумма 2 млн рублей", "2000000"),
        ("создай контракт сумма 2,5 миллиона", "2500000"),
    ],
)
def test_amount_keeps_multiplier(tmp_path, text, amount):
    model = make_model(tmp_path / "unused.pkl")
    entities = asyncio.run(model.extract_entities_async(text, "create_contract"))
    assert entities.get("amount") == amount


def test_amount_multiplier_ignores_unrelated_words():
    assert ConfigurableIntentClassifier._apply_amount_multiplier("100", " канцтоваров") == "100"


def test_model_trains_saves_and_reloads(tmp_path):
    """Обучение из датасета команды: ловит несовместимость с текущим scikit-learn."""
    path = tmp_path / "model.pkl"
    model = make_model(path)
    data = [(text, intent) for text, intent in DATASET]
    record = asyncio.run(model.train_async(data))
    assert record["test_size"] < len(data) * 0.15  # test_size берётся из settings.json
    asyncio.run(model.save_model_async())

    # Загружается только файл, созданный этим же тестом
    loaded = make_model(path)
    asyncio.run(loaded.load_model_async())
    result = asyncio.run(loaded.predict_async("Создать закупку", return_probabilities=True))
    assert result["intent"] == "create_zakupka"
    assert sum(result["all_probabilities"].values()) == pytest.approx(1.0)


@pytest.mark.parametrize("data_type", ["contract", "ks", "zakupka", "company"])
def test_complete_data_reports_missing_fields(handlers, data_type):
    result = handlers.complete_creation_data(data_type, {})
    assert result["status"] == "needs_more_info"
    assert result["type"] == f"create_{data_type}_needs_more_info"
    assert result["missing_fields"]


def test_complete_data_ready_and_zakupka_texts(handlers):
    result = handlers.complete_creation_data(
        "zakupka",
        {"procurement_name": "Бумага", "procurement_amount": 10, "customer_name": "ООО Организация-1837",
         "customer_inn": "0030736091"},
    )
    assert result["status"] == "ready_to_create"
    assert "закуп" in result["message"].lower()
    assert handlers.complete_creation_data("unknown", {}) is None


def test_excel_empty_cells_become_none(tmp_path):
    path = tmp_path / "synthetic.xlsx"
    pd.DataFrame(
        {"id": [1, 2], "name": ["a", None], "category": [None, None], "date": pd.to_datetime(["2025-01-02", None])}
    ).to_excel(path, index=False)
    rows = Utils.universal_conventer_xls_to_json(str(path))
    assert rows[0] == {"id": 1, "name": "a", "category": None, "date": "2025-01-02 00:00:00"}
    assert rows[1] == {"id": 2, "name": None, "category": None, "date": None}


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("POSTGRES_PASSWORD", "hunter2-synthetic"),
        ("APP_SECRET", "hunter2-synthetic"),
        ("API_TOKEN", "hunter2-synthetic"),
        ("DATABASE_URL", "postgresql://user:hunter2-synthetic@db:5432/app"),
    ],
)
def test_secrets_are_masked(key, value):
    assert "hunter2" not in EnvReader.mask_value(key, value)


def test_plain_values_are_not_masked():
    assert EnvReader.mask_value("LOGGER_NAME", "AEProject") == "AEProject"


def test_storage_uses_installed_drivers():
    storage = PostgresStorage("postgresql://postgres:postgres@localhost:1/none")
    asyncio.run(storage.initialize())  # соединение не открывается
    assert storage.engine.driver == "psycopg2"
    assert storage.async_engine.driver == "asyncpg"


@pytest.mark.parametrize(("kind", "label"), [("contract", "контракта"), ("session", "КС")])
def test_excel_row_without_required_field_is_skipped(monkeypatch, kind, label):
    """Одна неполная строка не должна срывать загрузку всей таблицы."""
    full = {
        f"Наименование {label}": "Синтетика", f"ID {label}": 1, f"Сумма {label}": 10.0,
        "Дата заключения контракта": "2025-01-01", "Дата создания КС": "2025-01-01",
        "Дата завершения КС": "2025-01-02", "Категория ПП первой позиции спецификации": None,
        "Наименование заказчика": "ООО Организация-1837", "ИНН заказчика": "0030736091",
        "Наименование поставщика": "ООО Организация-1838", "ИНН поставщика": "0053009226",
        "Закон-основание": "44-ФЗ",
    }
    broken = {**full, f"ID {label}": 2, f"Сумма {label}": None}
    monkeypatch.setattr(Utils, "universal_conventer_xls_to_json", lambda *args: [broken, full])
    storage = PostgresStorage("postgresql://unused")
    inserted = []

    async def fake_insert(table, data, ignore_conflicts=False):
        inserted.extend(data)
        return len(data)

    monkeypatch.setattr(storage, "execute_insert", fake_insert)
    count = asyncio.run(getattr(storage, f"insert_{kind}s_from_excel")("synthetic.xlsx"))
    assert count == 1
    assert inserted[0][f"{kind}_id"] == 1
    assert inserted[0]["category_pp_first_position"] is None


def test_inn_keeps_leading_zeros(tmp_path, handlers):
    """ИНН хранится строкой: синтетические ИНН начинаются с 00."""
    path = tmp_path / "synthetic.xlsx"
    pd.DataFrame({"ИНН заказчика": ["0012345678"], "ИНН поставщика": ["001234567890"]}).to_excel(path, index=False)
    rows = Utils.universal_conventer_xls_to_json(str(path))
    assert rows == [{"ИНН заказчика": "0012345678", "ИНН поставщика": "001234567890"}]
    assert handlers._parse_inn_safe("ИНН 0012345678") == "0012345678"


def test_bundled_spreadsheets_are_synthetic():
    """Защита от случайного возврата настоящих данных."""
    for kind in ("contracts", "sessions"):
        book = pd.ExcelFile(BACKEND / f"src/assets/{kind}.xlsx")
        assert book.sheet_names == ["data"]
        rows = Utils.universal_conventer_xls_to_json(str(BACKEND / f"src/assets/{kind}.xlsx"))
        for row in rows:
            assert row["ИНН заказчика"].startswith("00") and row["ИНН поставщика"].startswith("00")
            for column in ("Наименование заказчика", "Наименование поставщика"):
                assert row[column].startswith(("ООО Организация-", "ИП Предприниматель-"))


def test_inn_is_not_treated_as_document_id_or_amount(handlers):
    entities = {"inn": "0012345678", "document_id": "0012345678", "amount": "12345678"}
    assert handlers._extract_search_params(entities, "по ИНН 0012345678") == {"inn_search": "0012345678"}
