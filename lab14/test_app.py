"""Лаб 14: «Жұмыспен қамту орталығы АЖ» прототипін Pytest арқылы автоматты тестілеу.
Тесттер Flask қолданбасын (3 деңгей) нақты seed деректерімен (SQLite) тексереді, SQL Server керек емес.
Іске қосу (репо түбінен):  pytest lab14 -v
Әр тесттің docstring-інде: «TC-нөмір | сипаттама | күтілетін нәтиже» (сапа есебінің кестесі осыдан жасалады)."""
import os
import sys

import pytest

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "tests"))

from app import build_sql_repositories, create_app  # noqa: E402
from sqlite_db import SqliteDatabase  # noqa: E402

PASSWORD = "123456"
SEEKER, EMPLOYER, ADMIN = "aigerim@mail.kz", "bakyt@techno.kz", "aidos@enbek.kz"


# ---------- көмекші функциялар ----------
def new_client(email=None):
    db = SqliteDatabase()
    app = create_app(build_sql_repositories(db))
    app.config["TESTING"] = True
    client = app.test_client()
    if email:
        login(client, email)
    return client, db


def csrf(client):
    client.get("/login")
    with client.session_transaction() as s:
        return s["csrf"]


def login(client, email, password=PASSWORD):
    return client.post("/login", data={"email": email, "password": password, "csrf_token": csrf(client)})


def post(client, url, **data):
    with client.session_transaction() as s:
        data["csrf_token"] = s["csrf"]
    return client.post(url, data=data, follow_redirects=True)


def count(db, sql, *params):
    return db.query(sql, params)[0]["n"]


@pytest.fixture
def anonymous():
    return new_client()


@pytest.fixture
def seeker():
    return new_client(SEEKER)


@pytest.fixture
def employer():
    return new_client(EMPLOYER)


@pytest.fixture
def admin():
    return new_client(ADMIN)


# ---------- 1. Аутентификация ----------
def test_login_page_opens(anonymous):
    """TC-01 | Кіру беті ашылады | HTTP 200"""
    client, _ = anonymous
    assert client.get("/login").status_code == 200


def test_login_correct(anonymous):
    """TC-02 | Дұрыс email және құпиясөзбен кіру | HTTP 302 (дашбордқа бағыттау)"""
    client, _ = anonymous
    response = login(client, SEEKER)
    assert response.status_code == 302
    assert client.get("/dashboard").status_code == 200


def test_login_wrong_password(anonymous):
    """TC-03 | Қате құпиясөзбен кіру | HTTP 200 (кіру беті қалады), жүйеге кірмейді"""
    client, _ = anonymous
    assert login(client, SEEKER, "қате-пароль").status_code == 200
    assert client.get("/dashboard").status_code == 302


def test_protected_page_requires_login(anonymous):
    """TC-04 | Кірмей қорғалған бетке өту | HTTP 302 (кіру бетіне бағыттау)"""
    client, _ = anonymous
    assert client.get("/vacancies").status_code == 302


# ---------- 2. Вакансиялар (оқу) ----------
def test_get_vacancies(seeker):
    """TC-05 | Вакансиялар тізімін алу | HTTP 200, тізімде «Junior аналитик» бар"""
    client, _ = seeker
    response = client.get("/vacancies")
    assert response.status_code == 200
    assert "Junior аналитик" in response.get_data(as_text=True)


def test_get_vacancy_by_id(seeker):
    """TC-06 | Вакансияны ID бойынша ашу (ID=1) | HTTP 200, атауы көрсетіледі"""
    client, _ = seeker
    response = client.get("/vacancies/1")
    assert response.status_code == 200
    assert "Junior аналитик" in response.get_data(as_text=True)


def test_vacancy_not_found(seeker):
    """TC-07 | Жоқ вакансияны ашу (ID=999) | HTTP 404"""
    client, _ = seeker
    assert client.get("/vacancies/999").status_code == 404


def test_seeker_does_not_see_closed_vacancies(seeker):
    """TC-08 | Жұмыс іздеуші жабық вакансияны көрмейді | жабық вакансия атауы тізімде жоқ"""
    client, db = seeker
    html = client.get("/vacancies").get_data(as_text=True)
    for row in db.query("select title from vacancies where status = 'closed'"):
        assert row["title"] not in html


# ---------- 3. Вакансияны қосу / өшіру-жабу ----------
def test_add_vacancy(employer):
    """TC-09 | Жұмыс беруші жаңа вакансия қосады | вакансия базада пайда болады"""
    client, db = employer
    before = count(db, "select count(*) n from vacancies")
    response = post(client, "/vacancies", title="Java негіздері", requirements="Java", salary="400000")
    assert "Вакансия жарияланды" in response.get_data(as_text=True)
    assert count(db, "select count(*) n from vacancies") == before + 1


def test_add_invalid_vacancy(employer):
    """TC-10 | Бос атаумен вакансия қосу | HTTP 400, базаға жазылмайды"""
    client, db = employer
    before = count(db, "select count(*) n from vacancies")
    response = client.post("/vacancies", data={"title": "", "salary": "abc", "csrf_token": csrf(client)})
    assert response.status_code == 400
    assert count(db, "select count(*) n from vacancies") == before


def test_close_vacancy(employer):
    """TC-11 | Жұмыс беруші өз вакансиясын жабады | күйі 'closed' болады"""
    client, db = employer
    post(client, "/vacancies/1/close")
    assert db.query("select status from vacancies where vacancy_id = 1")[0]["status"] == "closed"


# ---------- 4. Өтінімдер ----------
def test_apply_for_vacancy(seeker):
    """TC-12 | Жұмыс іздеуші ашық вакансияға өтінім береді | өтінім базада пайда болады"""
    client, db = seeker
    vacancy = db.query("select vacancy_id from vacancies where status = 'open' and vacancy_id not in "
                       "(select vacancy_id from applications where seeker_id = 1) limit 1")[0]["vacancy_id"]
    before = count(db, "select count(*) n from applications where seeker_id = 1")
    response = post(client, "/vacancies/%d/apply" % vacancy)
    assert "Өтінім қабылданды" in response.get_data(as_text=True)
    assert count(db, "select count(*) n from applications where seeker_id = 1") == before + 1


def test_apply_to_closed_vacancy(seeker):
    """TC-13 | Жабық вакансияға өтінім беру | өтінім жасалмайды"""
    client, db = seeker
    closed = db.query("select vacancy_id from vacancies where status = 'closed'")[0]["vacancy_id"]
    before = count(db, "select count(*) n from applications")
    post(client, "/vacancies/%d/apply" % closed)
    assert count(db, "select count(*) n from applications") == before


def test_duplicate_application(seeker):
    """TC-14 | Бір вакансияға екінші рет өтінім беру | өтінім қайталанбайды"""
    client, db = seeker
    vacancy = db.query("select vacancy_id from applications where seeker_id = 1 limit 1")[0]["vacancy_id"]
    before = count(db, "select count(*) n from applications where seeker_id = 1 and vacancy_id = ?", vacancy)
    post(client, "/vacancies/%d/apply" % vacancy)
    assert count(db, "select count(*) n from applications where seeker_id = 1 and vacancy_id = ?", vacancy) == before == 1


# ---------- 5. Қауіпсіздік және рөлдер ----------
def test_role_access_denied(seeker):
    """TC-15 | Жұмыс іздеуші әкімші бетін (/users) ашады | HTTP 403"""
    client, _ = seeker
    assert client.get("/users").status_code == 403


def test_csrf_token_required(anonymous):
    """TC-16 | CSRF токенсіз POST жіберу | HTTP 400"""
    client, _ = anonymous
    response = client.post("/login", data={"email": SEEKER, "password": PASSWORD})
    assert response.status_code == 400


def test_sql_injection_blocked(anonymous):
    """TC-17 | Email өрісіне SQL Injection жазу (' OR 1=1 --) | кіру жасалмайды"""
    client, _ = anonymous
    login(client, "' OR 1=1 --", "кез келген")
    assert client.get("/dashboard").status_code == 302


def test_xss_is_escaped(employer):
    """TC-18 | Вакансия атауына <script> жазу | HTML-де экрандалады, орындалмайды"""
    client, _ = employer
    post(client, "/vacancies", title="<script>alert(1)</script>", requirements="x", salary="1")
    html = client.get("/vacancies").get_data(as_text=True)
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;" in html


# ---------- 6. Әкімші ----------
def test_admin_creates_user(admin):
    """TC-19 | Әкімші жаңа пайдаланушы қосады | пайдаланушы базада пайда болады"""
    client, db = admin
    before = count(db, "select count(*) n from users")
    post(client, "/users", full_name="Тест Қолданушы", email="test@mail.kz", password="123456",
         role="job_seeker", phone="+77000000000")
    assert count(db, "select count(*) n from users") == before + 1


def test_reports_page(admin):
    """TC-20 | Әкімші есеп бетін ашады | HTTP 200"""
    client, _ = admin
    assert client.get("/reports").status_code == 200
