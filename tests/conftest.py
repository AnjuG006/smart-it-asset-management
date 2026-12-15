"""Tests run against a real PostgreSQL database named by TEST_DATABASE_URL.
The database is wiped before every test, so never point this at real data."""
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

test_url = os.environ.get("TEST_DATABASE_URL")
if not test_url:
    pytest.exit("Set TEST_DATABASE_URL to an empty, disposable PostgreSQL database.", returncode=1)
os.environ["DATABASE_URL"] = test_url

from fastapi.testclient import TestClient  # noqa: E402

from app.init_db import run_sql_file  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture
def client():
    run_sql_file("schema.sql")
    with TestClient(app) as test_client:
        yield test_client
