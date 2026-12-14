"""Test setup: every test run gets its own throw-away database full of demo data.

ELI5: before the tests start we point AjaxOS at a temporary database file, so
running the tests can never touch real data, then hand each test a "client" that
can call the API the way a browser would.
"""
from __future__ import annotations

import os
import tempfile

import pytest

_tmp = tempfile.mkdtemp(prefix="ajaxos-test-")
os.environ["AJAXOS_DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["AJAXOS_DEMO_MODE"] = "1"

from fastapi.testclient import TestClient  # noqa: E402

from ajaxos.main import create_app  # noqa: E402
from ajaxos.services.seed import DEMO_PASSWORD  # noqa: E402

HEADERS = {"X-AjaxOS": "1"}


@pytest.fixture(scope="session")
def app():
    return create_app()


def _client(app, email: str) -> TestClient:
    c = TestClient(app)
    c.__enter__()  # runs the start-up (create tables + demo data)
    r = c.post("/api/auth/login", json={"email": email, "password": DEMO_PASSWORD}, headers=HEADERS)
    assert r.status_code == 200, r.text
    c.headers.update(HEADERS)
    return c


@pytest.fixture(scope="session")
def admin(app):
    return _client(app, "alex.morgan@ajaxbuilding.com")


@pytest.fixture(scope="session")
def pm(app):
    return _client(app, "priya.shah@ajaxbuilding.com")


@pytest.fixture(scope="session")
def superintendent(app):
    return _client(app, "marcus.bell@ajaxbuilding.com")


@pytest.fixture(scope="session")
def viewer(app):
    return _client(app, "sam.whitfield@ajaxbuilding.com")


@pytest.fixture(scope="session")
def guest(app):
    """Someone from outside the company (an owner's rep): a viewer whose email isn't on a company domain."""
    return _client(app, "jordan.lee@harborpoint-owner.example.com")


@pytest.fixture(scope="session")
def pid(admin):
    """The id of the main demo project (24-031)."""
    return next(p["id"] for p in admin.get("/api/projects").json() if p["number"] == "24-031")
