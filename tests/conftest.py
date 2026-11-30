import copy
import pytest
from fastapi.testclient import TestClient

from app import data
from app.main import app


@pytest.fixture(autouse=True)
def reset_data():
    snapshot = copy.deepcopy(data.BOOKS)
    yield
    data.BOOKS.clear()
    data.BOOKS.update(snapshot)


@pytest.fixture
def client():
    return TestClient(app, raise_server_exceptions=False)


def pytest_html_report_title(report):
    report.title = "Library API — отчёт о тестировании"


def pytest_html_results_table_header(cells):
    cells.insert(2, "<th>Описание</th>")


def pytest_html_results_table_row(report, cells):
    cells.insert(2, f"<td>{getattr(report, 'description', '')}</td>")


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    report.description = (item.function.__doc__ or "").strip()
