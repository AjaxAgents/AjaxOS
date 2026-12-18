"""Accounts on a real site: adding people, one-time setup codes, choosing a password, and slowing down guessing.

ELI5: a live AjaxOS has no shared demo password. An admin adds a person and gets a one-time setup code; the person uses
it once to choose their own password. These tests walk that path and try to break each rule (ACC-1 .. ACC-6 in
services/accounts.py): reusing a code, an expired code, a short password, guessing too often, resetting someone.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine, select

from ajaxos.models import User, utcnow
from ajaxos.services import accounts
from ajaxos.services.accounts import (
    CODE_ALPHABET, MIN_PASSWORD, THROTTLE_LIMIT, code_hash, ensure_admins, is_demo_database, name_from_email,
    new_setup_code, normalize_code, password_problem, setup_code_ok,
)
from ajaxos.services.seed import demo_emails

HEADERS = {"X-AjaxOS": "1"}  # the safety header every change must carry (main.SecurityMiddleware)

GOOD_PASSWORD = "correct horse battery"


def _anon(app) -> TestClient:
    c = TestClient(app)
    c.__enter__()
    c.headers.update(HEADERS)
    return c


def test_setup_codes_are_random_readable_and_compared_loosely():
    code = new_setup_code()
    assert len(code) == 14 and code[4] == code[9] == "-"
    assert all(ch in CODE_ALPHABET for ch in code.replace("-", ""))
    assert new_setup_code() != code
    assert normalize_code(" k7qm-2xra 9dpw ") == "K7QM2XRA9DPW"
    assert code_hash("k7qm 2xra 9dpw") == code_hash("K7QM-2XRA-9DPW")


def test_acc3_password_rules():
    assert password_problem("short", "a@b.com") == f"Use at least {MIN_PASSWORD} characters."
    assert password_problem("pat@ajaxbuilding.com", "pat@ajaxbuilding.com") is not None
    assert password_problem("x" * 201, "a@b.com") is not None
    assert password_problem(GOOD_PASSWORD, "a@b.com") is None


def test_name_from_email():
    assert name_from_email("jack.lund@ajaxbuilding.com") == "Jack Lund"
    assert name_from_email("mary-ann_smith@x.com") == "Mary Ann Smith"


def test_acc1_admin_issued_code_works_once_until_it_expires():
    u = User(email="pat@ajaxbuilding.com", name="Pat", password_hash="")
    db = Session(create_engine("sqlite://"))
    SQLModel.metadata.create_all(db.get_bind())
    code = accounts.issue_setup_code(db, u)
    assert setup_code_ok(u, code) and setup_code_ok(u, code.lower().replace("-", " "))
    assert not setup_code_ok(u, "AAAA-BBBB-CCCC") and not setup_code_ok(u, "")
    u.setup_expires_at = utcnow() - timedelta(minutes=1)
    assert not setup_code_ok(u, code)  # expired
    u.setup_expires_at = utcnow() + timedelta(days=1)
    accounts.finish_setup(db, u, code, GOOD_PASSWORD)
    assert not setup_code_ok(u, code) and u.password_hash and u.password_set_at  # used up
    u.is_active = False
    assert not setup_code_ok(u, accounts.issue_setup_code(db, u))  # switched-off accounts can't set up


def test_acc2_server_code_works_once_per_code_and_only_for_named_admins(monkeypatch):
    monkeypatch.setattr(accounts, "settings", replace(accounts.settings, setup_code="BOSS-CODE-2026", admin_emails=("boss@ajaxbuilding.com",)))
    db = Session(create_engine("sqlite://"))
    boss = User(email="boss@ajaxbuilding.com", name="Boss", role="admin", password_hash="")
    other = User(email="pat@ajaxbuilding.com", name="Pat", role="admin", password_hash="")
    assert setup_code_ok(boss, "boss code 2026")
    assert not setup_code_ok(other, "BOSS-CODE-2026")  # not on the admin list
    accounts.finish_setup(db, boss, "boss code 2026", GOOD_PASSWORD)
    assert not setup_code_ok(boss, "BOSS-CODE-2026")  # used once: this code is spent for this person
    # An operator puts a NEW code on the server: that one works (the way to rescue a locked-out admin), once.
    monkeypatch.setattr(accounts, "settings", replace(accounts.settings, setup_code="NEW2-CODE-2027"))
    assert setup_code_ok(boss, "NEW2-CODE-2027") and not setup_code_ok(boss, "BOSS-CODE-2026")
    monkeypatch.setattr(accounts, "settings", replace(accounts.settings, setup_code=""))
    assert not setup_code_ok(User(email="boss@ajaxbuilding.com", name="B", password_hash=""), "")  # no server code set


def test_ensure_admins_adds_and_promotes_but_never_demotes(monkeypatch):
    monkeypatch.setattr(accounts, "settings", replace(accounts.settings, admin_emails=("boss@ajaxbuilding.com", "pat@ajaxbuilding.com")))
    engine = create_engine("sqlite://")
    SQLModel.metadata.create_all(engine)
    with Session(engine) as db:
        db.add(User(email="pat@ajaxbuilding.com", name="Pat", role="viewer", password_hash=""))
        db.add(User(email="sam@ajaxbuilding.com", name="Sam", role="admin", password_hash=""))
        db.commit()
        assert ensure_admins(db) == ["boss@ajaxbuilding.com"]
        roles = {u.email: (u.role, u.name, u.password_hash) for u in db.exec(select(User)).all()}
        assert roles["boss@ajaxbuilding.com"] == ("admin", "Boss", "")
        assert roles["pat@ajaxbuilding.com"][0] == "admin" and roles["sam@ajaxbuilding.com"][0] == "admin"
        assert ensure_admins(db) == []  # running again changes nothing


def test_acc6_demo_data_only_goes_into_a_demo_database():
    engine = create_engine("sqlite://")
    SQLModel.metadata.create_all(engine)
    with Session(engine) as db:
        assert is_demo_database(db, demo_emails())  # empty
        db.add(User(email="alex.morgan@ajaxbuilding.com", name="Alex", password_hash=""))  # a legacy demo address
        db.commit()
        assert is_demo_database(db, demo_emails())
        db.add(User(email="jack.lund@ajaxbuilding.com", name="Jack", password_hash=""))
        db.commit()
        assert not is_demo_database(db, demo_emails())


def test_admin_adds_a_person_who_sets_their_own_password(app, admin):
    r = admin.post("/api/users", json={"name": "Robin  Diaz", "email": " Robin.Diaz@AjaxBuilding.com ", "title": "Project Engineer", "role": "viewer"})
    assert r.status_code == 200, r.text
    person, code = r.json()["user"], r.json()["setup_code"]
    assert person["email"] == "robin.diaz@ajaxbuilding.com" and person["name"] == "Robin Diaz"
    assert not person["password_set"] and person["setup_pending"] and person["cmic_ok"]  # company email
    assert admin.post("/api/users", json={"name": "Again", "email": "robin.diaz@ajaxbuilding.com"}).status_code == 409
    for bad in ({"name": "X", "email": "not-an-email"}, {"name": "", "email": "a@b.com"}, {"name": "X", "email": "a@b.com", "role": "boss"}):
        assert admin.post("/api/users", json=bad).status_code == 422, bad

    c = _anon(app)
    assert c.post("/api/auth/login", json={"email": person["email"], "password": ""}).status_code == 401  # no password yet
    assert c.post("/api/auth/setup", json={"email": person["email"], "code": code, "password": "short"}).status_code == 422
    assert c.post("/api/auth/setup", json={"email": person["email"], "code": "AAAA-BBBB-CCCC", "password": GOOD_PASSWORD}).status_code == 400
    r = c.post("/api/auth/setup", json={"email": person["email"], "code": code.lower(), "password": GOOD_PASSWORD})
    assert r.status_code == 200 and r.json()["email"] == person["email"]
    assert c.get("/api/auth/me").status_code == 200  # signed straight in
    assert c.post("/api/auth/setup", json={"email": person["email"], "code": code, "password": GOOD_PASSWORD + "!"}).status_code == 400  # used up
    assert _anon(app).post("/api/auth/login", json={"email": person["email"], "password": GOOD_PASSWORD}).status_code == 200

    # ACC-5: a new code is a reset - the old password stops working and open sessions end.
    r = admin.post(f"/api/users/{person['id']}/setup-code")
    assert r.status_code == 200 and r.json()["user"]["setup_pending"] and not r.json()["user"]["password_set"]
    assert c.get("/api/auth/me").status_code == 401
    assert _anon(app).post("/api/auth/login", json={"email": person["email"], "password": GOOD_PASSWORD}).status_code == 401
    actions = [e["action"] for e in admin.get("/api/audit").json()]
    assert {"user.add", "user.password_set", "user.setup_code"} <= set(actions)


def test_only_admins_add_people_and_nobody_resets_themselves(admin, pm):
    assert pm.post("/api/users", json={"name": "X", "email": "x@ajaxbuilding.com"}).status_code == 403
    me = admin.get("/api/auth/me").json()
    assert admin.post(f"/api/users/{me['id']}/setup-code").status_code == 422
    assert admin.post("/api/users/999999/setup-code").status_code == 404


def test_acc4_too_many_wrong_tries_and_that_email_waits(app):
    c = _anon(app)
    email = "nobody.here@ajaxbuilding.com"
    for _ in range(THROTTLE_LIMIT):
        assert c.post("/api/auth/login", json={"email": email, "password": "guess-guess-guess"}).status_code == 401
    assert c.post("/api/auth/login", json={"email": email, "password": "guess-guess-guess"}).status_code == 429
    assert c.post("/api/auth/setup", json={"email": email, "code": "AAAA-BBBB-CCCC", "password": GOOD_PASSWORD}).status_code == 429
    assert c.post("/api/auth/login", json={"email": "someone.else@ajaxbuilding.com", "password": "x"}).status_code == 401  # others unaffected


def test_adding_a_building_department(admin, viewer):
    assert admin.post("/api/ahj", json={"name": "Town of Example", "portal_url": "http://insecure.example"}).status_code == 422
    assert admin.post("/api/ahj", json={"name": "  "}).status_code == 422
    assert viewer.post("/api/ahj", json={"name": "Town of Example"}).status_code == 403
    r = admin.post("/api/ahj", json={"name": "Town of Example", "jurisdiction": "Example, FL", "portal_url": "https://permits.example"})
    assert r.status_code == 200 and r.json()["id"]
    assert any(a["name"] == "Town of Example" for a in admin.get("/api/ahj").json())


def test_old_demo_databases_get_the_new_demo_domain():
    from ajaxos.services.seed import move_demo_emails

    engine = create_engine("sqlite://")
    SQLModel.metadata.create_all(engine)
    with Session(engine) as db:
        db.add(User(email="alex.morgan@ajaxbuilding.com", name="Alex Morgan", role="admin", password_hash="x"))
        db.add(User(email="real.person@ajaxbuilding.com", name="Real Person", password_hash="x"))
        db.commit()
        assert move_demo_emails(db) == 1
        emails = set(db.exec(select(User.email)).all())
        assert emails == {"alex.morgan@ajax.example", "real.person@ajaxbuilding.com"}  # only demo people move
        assert move_demo_emails(db) == 0


def test_demo_link_only_on_a_live_site_and_only_https(app, monkeypatch):
    from ajaxos import config
    from ajaxos.api import auth

    assert config._https(" https://ajaxos-demo.example.io/ ") == "https://ajaxos-demo.example.io"
    for bad in ("http://plain.example", "javascript:alert(1)", "https://has space.example", ""):
        assert config._https(bad) == "", bad
    c = _anon(app)
    assert c.get("/api/auth/demo-link").json() == {"url": ""}  # this test server IS a demo: it has its own accounts
    monkeypatch.setattr(auth, "settings", replace(auth.settings, demo_mode=False, demo_url="https://ajaxos-demo.example.io"))
    assert c.get("/api/auth/demo-link").json() == {"url": "https://ajaxos-demo.example.io"}
