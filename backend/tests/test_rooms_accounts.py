"""Hosting rooms as a logged-in account: no professor check, works from any device.

Each Flask test client has its own cookie jar, so two clients on one app behave like two
laptops talking to the same server.
"""
import pytest

from app import create_app
from labs.rooms import questions as qmod

from tests.test_rooms import H, fake_questions, join, make_room, state, teacher


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setattr(qmod, "generate", fake_questions)
    a = create_app()
    a.config["ROOMS_DB"] = str(tmp_path / "rooms.sqlite3")
    return a


@pytest.fixture
def sign_up(outbox):
    def _sign_up(client, name, email):
        r = client.post("/api/auth/signup", json={"name": name, "email": email, "password": "longenough"})
        assert r.status_code == 200 and r.get_json()["pending"], r.get_json()
        r = client.post("/api/auth/verify", json={"code": outbox[-1]["code"]})
        assert r.status_code == 200, r.get_json()
    return _sign_up


def device(app):
    """A new laptop: its own cookies (login) and its own browser token."""
    c = app.test_client()
    return c, teacher(c)


def log_in(client, email):
    r = client.post("/api/auth/login", json={"email": email, "password": "longenough"})
    assert r.status_code == 200, r.get_json()


def mine(client, token):
    r = client.get("/api/rooms/mine", headers=H(token))
    assert r.status_code == 200, r.get_json()
    return [room["code"] for room in r.get_json()["rooms"]]


def test_account_rooms_follow_the_user_to_another_device(app, sign_up):
    laptop, t1 = device(app)
    sign_up(laptop, "Aya", "aya@mail.aub.edu")
    code = make_room(laptop, t1)

    ipad, t2 = device(app)
    assert mine(ipad, t2) == []  # a guest on the iPad sees nothing
    log_in(ipad, "aya@mail.aub.edu")
    assert mine(ipad, t2) == [code]
    join(app.test_client(), code, "Student")
    assert ipad.post(f"/api/rooms/{code}/start", headers=H(t2)).status_code == 200
    assert state(ipad, code, t2)["role"] == "host"


def test_logged_in_user_with_unknown_token_can_still_host(app, sign_up):
    laptop, _ = device(app)
    sign_up(laptop, "Aya", "aya@mail.aub.edu")
    stale = "token-from-a-deleted-rooms-database"
    code = make_room(laptop, stale)
    assert mine(laptop, stale) == [code]


def test_guest_rooms_move_into_the_account_on_first_login(app, sign_up):
    laptop, t = device(app)
    code = make_room(laptop, t)  # made as a guest
    sign_up(laptop, "Aya", "aya@mail.aub.edu")
    assert mine(laptop, t) == [code]
    ipad, t2 = device(app)
    log_in(ipad, "aya@mail.aub.edu")
    assert mine(ipad, t2) == [code]


def test_after_logout_the_browser_token_no_longer_opens_the_account(app, sign_up):
    laptop, t = device(app)
    sign_up(laptop, "Aya", "aya@mail.aub.edu")
    code = make_room(laptop, t)  # links this browser's token to the account
    laptop.post("/api/auth/logout")
    r = laptop.get("/api/rooms/mine", headers=H(t))
    assert r.status_code == 403  # the frontend then asks for a new guest token
    fresh = teacher(laptop)
    assert mine(laptop, fresh) == []
    assert laptop.get(f"/api/rooms/{code}/state", headers=H(fresh)).status_code == 403


def test_another_account_cannot_control_the_room(app, sign_up):
    laptop, t1 = device(app)
    sign_up(laptop, "Aya", "aya@mail.aub.edu")
    code = make_room(laptop, t1)
    other, t2 = device(app)
    sign_up(other, "Lina", "lina@mail.aub.edu")
    join(app.test_client(), code, "Student")
    assert other.post(f"/api/rooms/{code}/start", headers=H(t2)).status_code == 403
    assert mine(other, t2) == []


def test_host_can_also_join_their_own_room_as_a_player(app, sign_up):
    laptop, t = device(app)
    sign_up(laptop, "Aya", "aya@mail.aub.edu")
    code = make_room(laptop, t)
    player = join(laptop, code, "Aya the student")  # same browser, another tab
    assert state(laptop, code, player)["role"] == "player"
    assert state(laptop, code, t)["role"] == "host"


def test_old_rooms_database_gets_the_new_column(tmp_path, app, sign_up):
    import sqlite3
    path = str(tmp_path / "old.sqlite3")
    old = sqlite3.connect(path)
    old.execute("CREATE TABLE teachers (id INTEGER PRIMARY KEY, token_hash TEXT NOT NULL UNIQUE, "
                "created_at INTEGER NOT NULL)")
    old.execute("INSERT INTO teachers (token_hash, created_at) VALUES ('x', 1)")
    old.commit(); old.close()
    app.config["ROOMS_DB"] = path
    laptop, t = device(app)
    sign_up(laptop, "Aya", "aya@mail.aub.edu")
    code = make_room(laptop, t)
    assert mine(laptop, t) == [code]
