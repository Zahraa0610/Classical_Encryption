import json

import pytest

from app import create_app
from core.registry import load_ciphers
from labs.rooms import db as store
from labs.rooms import duel
from labs.rooms import questions as qmod
from labs.rooms import routes
from labs.rooms.questions import generate, mask_formula, public
from labs.rooms.routes import rank


# ---------------------------------------------------------------- fixtures ---
class Clock:
    def __init__(self):
        self.t = 1_000_000

    def __call__(self):
        return self.t

    def tick(self, ms):
        self.t += ms


@pytest.fixture
def clock(monkeypatch):
    c = Clock()
    monkeypatch.setattr(store, "now_ms", c)
    return c


@pytest.fixture
def db_path(tmp_path):
    return str(tmp_path / "rooms.sqlite3")


@pytest.fixture
def client(db_path, clock):
    app = create_app()
    app.config["ROOMS_DB"] = db_path
    return app.test_client()


def fake_questions(cipher_ids, count, direction="encrypt", rnd=None):
    """Known, unique answers so a leak is easy to spot in the JSON."""
    return [{"cipherId": "caesar", "cipherName": "Caesar", "kind": "final", "direction": direction,
             "source": f"WORD{i}", "keyText": "shift = 3", "prompt": f"Question {i}?",
             "stepInput": None, "hint": None, "answer": f"SECRETANSWER{i}", "steps": []}
            for i in range(count)]


@pytest.fixture
def fake(monkeypatch):
    monkeypatch.setattr(qmod, "generate", fake_questions)


def H(token):
    return {"X-Room-Token": token}


def teacher(client):
    return client.post("/api/rooms/teacher").get_json()["teacherToken"]


def make_room(client, t, **over):
    body = {"title": "Test room", "mode": "competition", "ciphers": ["caesar"], "count": 3,
            "timeLimitMin": 5, **over}
    r = client.post("/api/rooms/create", json=body, headers=H(t))
    assert r.status_code == 200, r.get_json()
    return r.get_json()["code"]


def join(client, code, name):
    r = client.post(f"/api/rooms/{code}/join", json={"name": name})
    assert r.status_code == 200, r.get_json()
    return r.get_json()["token"]


def state(client, code, token):
    r = client.get(f"/api/rooms/{code}/state", headers=H(token))
    assert r.status_code == 200, r.get_json()
    return r.get_json()


def answer(client, code, token, index, text):
    return client.post(f"/api/rooms/{code}/answer", json={"index": index, "answer": text},
                       headers=H(token))


# ------------------------------------------------------------- discovery ---
def test_blueprint_is_auto_discovered():
    assert "rooms" in create_app().blueprints


# --------------------------------------------------------------- ranking ---
def test_rank_most_correct_then_lowest_time():
    stats = [
        {"name": "Slow", "correct": 3, "timeMs": 9000},
        {"name": "Fast", "correct": 3, "timeMs": 4000},
        {"name": "Best", "correct": 4, "timeMs": 20000},
        {"name": "Low", "correct": 1, "timeMs": 100},
        {"name": "Twin", "correct": 3, "timeMs": 9000},
    ]
    out = rank(stats)
    assert [s["name"] for s in out] == ["Best", "Fast", "Slow", "Twin", "Low"]
    assert [s["rank"] for s in out] == [1, 2, 3, 3, 5]  # same score and time share a rank


def test_ranking_through_the_api(client, clock, fake):
    t = teacher(client)
    code = make_room(client, t, count=2)
    ana, ben, cy = join(client, code, "Ana"), join(client, code, "Ben"), join(client, code, "Cy")
    assert client.post(f"/api/rooms/{code}/start", headers=H(t)).status_code == 200
    # Ana: 2 correct, slow. Ben: 2 correct, fast. Cy: 1 correct, fastest.
    clock.tick(1000); answer(client, code, cy, 0, "SECRETANSWER0"); answer(client, code, cy, 1, "nope")
    clock.tick(1000); answer(client, code, ben, 0, "SECRETANSWER0")
    clock.tick(1000); answer(client, code, ben, 1, "SECRETANSWER1")
    clock.tick(5000); answer(client, code, ana, 0, "SECRETANSWER0")
    clock.tick(5000); answer(client, code, ana, 1, "SECRETANSWER1")
    s = state(client, code, t)
    assert s["room"]["status"] == "ended"  # everybody finished
    assert [(p["name"], p["correct"], p["timeMs"]) for p in s["leaderboard"]] == [
        ("Ben", 2, 3000), ("Ana", 2, 13000), ("Cy", 1, 1000)]
    assert [p["name"] for p in s["podium"]] == ["Ben", "Ana", "Cy"]


# ------------------------------------------------------------ generation ---
@pytest.mark.parametrize("cipher_id", sorted(load_ciphers()))
@pytest.mark.parametrize("direction", ["encrypt", "decrypt"])
def test_generation_works_with_every_cipher(cipher_id, direction):
    qs = generate([cipher_id], 12, direction)
    assert len(qs) == 12
    for i, q in enumerate(qs):
        assert q["cipherId"] == cipher_id and str(q["answer"]).strip()
        assert q["kind"] in ("step", "final") and q["prompt"] and q["keyText"]
        p = public(q, i)
        assert "answer" not in p and "steps" not in p and "fullAnswer" not in p
    assert any(q["kind"] == "final" for q in qs)


def test_mask_formula_hides_the_result():
    assert mask_formula("C = (5 x 7 + 8) mod 26 = 43 mod 26 = 17 -> R") == "C = (5 x 7 + 8) mod 26 = ?"
    assert mask_formula("(7 + 3) mod 26 = 10 -> K") == "(7 + 3) mod 26 = ?"
    assert mask_formula("H -> I") == "H -> ?"
    assert mask_formula(None) is None


def test_real_questions_are_the_same_for_everyone(client, clock):
    t = teacher(client)
    code = make_room(client, t, ciphers=sorted(load_ciphers()), count=5)
    a, b = join(client, code, "Ana"), join(client, code, "Ben")
    client.post(f"/api/rooms/{code}/start", headers=H(t))
    assert state(client, code, a)["question"] == {**state(client, code, b)["question"]}


# ----------------------------------------------------------------- tokens ---
def test_missing_and_wrong_tokens_are_rejected(client, fake):
    t = teacher(client)
    code = make_room(client, t)
    p = join(client, code, "Ana")
    r = client.get(f"/api/rooms/{code}/state")
    assert r.status_code == 401 and r.get_json()["reason"] == "no_token"
    r = client.get(f"/api/rooms/{code}/state", headers=H("not-a-real-token"))
    assert r.status_code == 403 and r.get_json()["reason"] == "forbidden"
    # a player cannot act as the host
    assert client.post(f"/api/rooms/{code}/start", headers=H(p)).status_code == 403
    # another professor cannot start someone else's room
    assert client.post(f"/api/rooms/{code}/start", headers=H(teacher(client))).status_code == 403
    # a player of one room cannot read another room
    other = make_room(client, t)
    assert client.get(f"/api/rooms/{other}/state", headers=H(p)).status_code == 403
    # creating a room needs a teacher token
    assert client.post("/api/rooms/create", json={"ciphers": ["caesar"]}).status_code == 401
    # the host cannot answer
    client.post(f"/api/rooms/{code}/start", headers=H(t))
    assert answer(client, code, t, 0, "x").status_code == 403


def test_token_is_not_stored_in_plain_text(client, db_path):
    t = teacher(client)
    raw = open(db_path, "rb").read() + (open(db_path + "-wal", "rb").read() if
                                         __import__("os").path.exists(db_path + "-wal") else b"")
    assert t.encode() not in raw


# ------------------------------------------------------------------- join ---
def test_duplicate_names_are_rejected_ignoring_case_and_spaces(client):
    code = make_room(client, teacher(client))
    join(client, code, "Ana Lee")
    for name in ("ana lee", "  ANA   LEE "):
        r = client.post(f"/api/rooms/{code}/join", json={"name": name})
        assert r.status_code == 409 and r.get_json()["reason"] == "name_taken"


@pytest.mark.parametrize("name", ["", "   ", None, "x" * 21, "bad\u0007name"])
def test_bad_names_are_rejected(client, name):
    code = make_room(client, teacher(client))
    r = client.post(f"/api/rooms/{code}/join", json={"name": name})
    assert r.status_code == 400 and r.get_json()["error"]


def test_join_wrong_code_full_started_and_ended(client, monkeypatch, fake):
    t = teacher(client)
    r = client.post("/api/rooms/ZZZZZZ/join", json={"name": "Ana"})
    assert r.status_code == 404 and "ZZZZZZ" in r.get_json()["error"]

    monkeypatch.setitem(routes.MAX_PLAYERS, "competition", 2)
    code = make_room(client, t)
    join(client, code.lower(), "Ana")             # codes are not case-sensitive
    join(client, f" {code[:3]}-{code[3:]} ", "Ben")  # spaces and a dash are ignored
    r = client.post(f"/api/rooms/{code}/join", json={"name": "Cy"})
    assert r.status_code == 409 and r.get_json()["reason"] == "full"

    code = make_room(client, t)
    join(client, code, "Ana")
    client.post(f"/api/rooms/{code}/start", headers=H(t))
    r = client.post(f"/api/rooms/{code}/join", json={"name": "Late"})
    assert r.status_code == 409 and r.get_json()["reason"] == "started"
    client.post(f"/api/rooms/{code}/end", headers=H(t))
    r = client.post(f"/api/rooms/{code}/join", json={"name": "Later"})
    assert r.status_code == 409 and r.get_json()["reason"] == "ended"


# ----------------------------------------------------------- answer leaks ---
def _all_secrets(count):
    return [f"SECRETANSWER{i}" for i in range(count)]


def test_state_never_contains_an_open_questions_answer(client, clock, fake):
    t = teacher(client)
    code = make_room(client, t, count=3)
    a, b = join(client, code, "Ana"), join(client, code, "Ben")
    client.post(f"/api/rooms/{code}/start", headers=H(t))

    def text(token):
        return json.dumps(state(client, code, token))

    for token in (a, b, t):
        assert not any(s in text(token) for s in _all_secrets(3))
    s = state(client, code, a)
    assert set(s["question"]) >= {"prompt", "keyText", "index"} and "answer" not in s["question"]

    # after answering, Ana only learns right/wrong; answers stay hidden until the room ends
    r = answer(client, code, a, 0, "wrong").get_json()
    assert r == {"ok": True, "index": 0, "correct": False, "finished": False}
    for token in (a, b, t):
        assert not any(s in text(token) for s in _all_secrets(3))

    client.post(f"/api/rooms/{code}/end", headers=H(t))
    s = state(client, code, a)
    assert [q["answer"] for q in s["review"]] == _all_secrets(3)
    assert s["review"][0]["mine"] == {"given": "wrong", "correct": False}
    assert s["review"][1]["mine"] is None


# ---------------------------------------------------------------- answers ---
def test_answers_ignore_case_and_surrounding_spaces_only(client, clock, fake):
    t = teacher(client)
    code = make_room(client, t, count=3)
    a = join(client, code, "Ana")
    client.post(f"/api/rooms/{code}/start", headers=H(t))
    assert answer(client, code, a, 0, "  secretanswer0 \n").get_json()["correct"] is True
    assert answer(client, code, a, 1, "SECRET ANSWER1").get_json()["correct"] is False
    assert answer(client, code, a, 2, "SecretAnswer2").get_json()["correct"] is True


def test_server_measures_time_and_order(client, clock, fake):
    t = teacher(client)
    code = make_room(client, t, count=3)
    a = join(client, code, "Ana")
    clock.tick(60_000)  # time spent in the lobby does not count
    client.post(f"/api/rooms/{code}/start", headers=H(t))
    clock.tick(4200)
    r = client.post(f"/api/rooms/{code}/answer", headers=H(a),
                    json={"index": 0, "answer": "SECRETANSWER0", "timeMs": 1})  # timeMs is ignored
    assert r.get_json()["correct"]
    # answering the same question again, skipping ahead, or a bad index is refused
    for index in (0, 2, "1", None):
        r = answer(client, code, a, index, "x")
        assert r.status_code in (400, 409)
    clock.tick(800)
    answer(client, code, a, 1, "x")
    me = state(client, code, a)
    assert me["leaderboard"][0]["timeMs"] == 5000 and me["me"]["currentIdx"] == 2
    assert me["question"]["index"] == 2


def test_empty_or_long_answers_are_rejected(client, clock, fake):
    t = teacher(client)
    code = make_room(client, t)
    a = join(client, code, "Ana")
    client.post(f"/api/rooms/{code}/start", headers=H(t))
    for bad in ("", "   ", None, "x" * 201):
        assert answer(client, code, a, 0, bad).status_code == 400


def test_answer_before_start_is_refused(client, fake):
    code = make_room(client, teacher(client))
    a = join(client, code, "Ana")
    r = answer(client, code, a, 0, "x")
    assert r.status_code == 409 and r.get_json()["reason"] == "not_started"


# ------------------------------------------------------------- room flow ---
def test_time_limit_ends_the_room(client, clock, fake):
    t = teacher(client)
    code = make_room(client, t, timeLimitMin=1)
    a = join(client, code, "Ana")
    client.post(f"/api/rooms/{code}/start", headers=H(t))
    s = state(client, code, a)
    assert s["room"]["endsAt"] - s["room"]["startsAt"] == 60_000
    clock.tick(59_999)
    assert state(client, code, a)["room"]["status"] == "running"
    clock.tick(1)
    s = state(client, code, a)
    assert s["room"]["status"] == "ended" and "question" not in s and len(s["podium"]) == 1
    r = answer(client, code, a, 0, "SECRETANSWER0")
    assert r.status_code == 409 and r.get_json()["reason"] == "ended"


def test_start_needs_a_player_and_only_once(client, fake):
    t = teacher(client)
    code = make_room(client, t)
    r = client.post(f"/api/rooms/{code}/start", headers=H(t))
    assert r.status_code == 409 and r.get_json()["reason"] == "empty"
    join(client, code, "Ana")
    assert client.post(f"/api/rooms/{code}/start", headers=H(t)).status_code == 200
    assert client.post(f"/api/rooms/{code}/start", headers=H(t)).status_code == 409


def test_host_ends_early_and_kicks_from_lobby(client, fake):
    t = teacher(client)
    code = make_room(client, t)
    a = join(client, code, "Ana")
    b = join(client, code, "Ben")
    ben_id = next(p["id"] for p in state(client, code, t)["players"] if p["name"] == "Ben")
    assert client.post(f"/api/rooms/{code}/kick", json={"playerId": ben_id}, headers=H(a)).status_code == 403
    assert client.post(f"/api/rooms/{code}/kick", json={"playerId": ben_id}, headers=H(t)).status_code == 200
    assert [p["name"] for p in state(client, code, t)["players"]] == ["Ana"]
    r = client.get(f"/api/rooms/{code}/state", headers=H(b))
    assert r.status_code == 403 and "removed" in r.get_json()["error"]
    assert client.post(f"/api/rooms/{code}/kick", json={"playerId": 9999}, headers=H(t)).status_code == 404

    client.post(f"/api/rooms/{code}/start", headers=H(t))
    a_id = state(client, code, a)["me"]["id"]
    assert client.post(f"/api/rooms/{code}/kick", json={"playerId": a_id}, headers=H(t)).status_code == 409
    assert client.post(f"/api/rooms/{code}/end", headers=H(t)).status_code == 200
    assert state(client, code, a)["room"]["status"] == "ended"


def test_rooms_survive_a_restart(db_path, clock, fake):
    first = create_app()
    first.config["ROOMS_DB"] = db_path
    c1 = first.test_client()
    t = teacher(c1)
    code = make_room(c1, t)
    a = join(c1, code, "Ana")

    second = create_app()  # like restarting Flask
    second.config["ROOMS_DB"] = db_path
    c2 = second.test_client()
    assert [p["name"] for p in state(c2, code, t)["players"]] == ["Ana"]
    assert state(c2, code, a)["me"]["name"] == "Ana"


def test_mine_lists_my_rooms_only(client):
    t1, t2 = teacher(client), teacher(client)
    c1 = make_room(client, t1, title="Mine")
    make_room(client, t2, title="Not mine")
    rooms = client.get("/api/rooms/mine", headers=H(t1)).get_json()["rooms"]
    assert [(r["code"], r["title"]) for r in rooms] == [(c1, "Mine")]


@pytest.mark.parametrize("over, words", [
    ({"ciphers": []}, "at least one cipher"),
    ({"ciphers": "caesar"}, "at least one cipher"),
    ({"ciphers": ["nope"]}, "Unknown cipher"),
    ({"count": 0}, "from 1 to 30"),
    ({"count": "abc"}, "whole number"),
    ({"count": 2.5}, "whole number"),
    ({"timeLimitMin": 61}, "from 1 to 60"),
    ({"title": "x" * 61}, "at most 60"),
    ({"mode": "chess"}, "Unknown room mode"),
])
def test_create_room_validation(client, over, words):
    body = {"title": "T", "mode": "competition", "ciphers": ["caesar"], "count": 3, "timeLimitMin": 5, **over}
    r = client.post("/api/rooms/create", json=body, headers=H(teacher(client)))
    assert r.status_code == 400 and words in r.get_json()["error"]


# =================================================================== DUEL ===
def make_duel(client, name="Ana", **over):
    body = {"mode": "duel", "name": name, "ciphers": ["caesar"], "count": 3, "questionTimeS": 20, **over}
    r = client.post("/api/rooms/create", json=body)  # no teacher token needed
    assert r.status_code == 200, r.get_json()
    j = r.get_json()
    return j["code"], j["token"]


def ready(client, code, token, value=True):
    return client.post(f"/api/rooms/{code}/ready", json={"ready": value}, headers=H(token))


def started_duel(client, clock, count=3):
    """Two players, both ready, countdown over: question 0 is open."""
    code, a = make_duel(client, count=count)
    b = join(client, code, "Ben")
    ready(client, code, a); ready(client, code, b)
    clock.tick(duel.COUNTDOWN_MS)
    return code, a, b


def ids(client, code, token):
    s = state(client, code, token)
    return s["me"]["id"], s["duel"]["opponent"]["id"]


def test_duel_creator_is_player_one_and_a_third_player_is_rejected(client):
    code, a = make_duel(client)
    s = state(client, code, a)
    assert s["role"] == "player" and s["room"]["mode"] == "duel"
    assert [p["name"] for p in s["players"]] == ["Ana"] and s["duel"]["opponent"] is None
    r = client.post(f"/api/rooms/{code}/join", json={"name": "ana"})
    assert r.status_code == 409 and r.get_json()["reason"] == "name_taken"
    join(client, code, "Ben")
    r = client.post(f"/api/rooms/{code}/join", json={"name": "Cy"})
    assert r.status_code == 409 and r.get_json()["reason"] == "full"
    assert "two players" in r.get_json()["error"]


def test_duel_has_no_host_actions(client, fake):
    code, a = make_duel(client)
    join(client, code, "Ben")
    for action in ("start", "end"):
        assert client.post(f"/api/rooms/{code}/{action}", headers=H(a)).status_code == 403


@pytest.mark.parametrize("over, words", [
    ({"name": ""}, "display name"),
    ({"ciphers": []}, "at least one cipher"),
    ({"count": 21}, "from 1 to 20"),
    ({"questionTimeS": 5}, "from 10 to 120"),
])
def test_duel_create_validation(client, over, words):
    body = {"mode": "duel", "name": "Ana", "ciphers": ["caesar"], "count": 3, "questionTimeS": 20, **over}
    r = client.post("/api/rooms/create", json=body)
    assert r.status_code == 400 and words in r.get_json()["error"]


def test_both_ready_starts_a_countdown_then_the_game(client, clock, fake):
    code, a = make_duel(client)
    # alone: being ready does not start anything
    ready(client, code, a)
    assert state(client, code, a)["room"]["status"] == "lobby"
    b = join(client, code, "Ben")
    assert state(client, code, b)["duel"]["opponent"]["ready"] is True
    ready(client, code, a, False)  # un-ready works
    ready(client, code, b)
    assert state(client, code, a)["room"]["status"] == "lobby"
    ready(client, code, a)
    s = state(client, code, a)
    assert s["room"]["status"] == "countdown" and s["duel"]["startsAt"] == clock.t + 3000
    assert "question" not in s
    r = answer(client, code, a, 0, "SECRETANSWER0")
    assert r.status_code == 409 and r.get_json()["reason"] == "not_started"
    clock.tick(2999)
    assert state(client, code, a)["room"]["status"] == "countdown"
    clock.tick(1)
    s = state(client, code, a)
    assert s["room"]["status"] == "running" and s["question"]["index"] == 0
    assert s["question"]["deadline"] == s["question"]["startedAt"] + 20_000
    assert ready(client, code, a).status_code == 409  # cannot un-ready mid-game


def test_first_correct_answer_wins_and_both_move_on(client, clock, fake):
    code, a, b = started_duel(client, clock)
    a_id, b_id = ids(client, code, a)
    clock.tick(1500)
    r = answer(client, code, b, 0, " secretanswer0 ").get_json()
    assert r["correct"] and r["won"]
    # Ana answers the same question a moment later: too late, and the winner is named
    r = answer(client, code, a, 0, "SECRETANSWER0")
    assert r.status_code == 409 and r.get_json()["reason"] == "too_late" and "Ben" in r.get_json()["error"]
    s = state(client, code, a)
    assert s["duel"]["scores"] == {str(a_id): 0, str(b_id): 1}
    assert s["duel"]["results"] == [{"index": 0, "prompt": "Question 0?", "cipherName": "Caesar",
                                     "answer": "SECRETANSWER0", "winnerId": b_id, "winnerName": "Ben",
                                     "timeMs": 1500}]
    # short reveal, then both players get question 1 at the same time
    assert "question" not in s and s["duel"]["nextAt"] == clock.t + duel.REVEAL_MS
    r = answer(client, code, a, 1, "SECRETANSWER1")
    assert r.status_code == 409 and r.get_json()["reason"] == "wrong_question"
    clock.tick(duel.REVEAL_MS)
    assert state(client, code, a)["question"]["index"] == 1 == state(client, code, b)["question"]["index"]


def test_wrong_answer_locks_out_for_two_seconds(client, clock, fake):
    code, a, b = started_duel(client, clock)
    r = answer(client, code, a, 0, "nope").get_json()
    assert r["correct"] is False and r["lockedUntil"] == clock.t + 2000
    assert state(client, code, a)["duel"]["lockedUntil"] == clock.t + 2000
    clock.tick(1999)
    r = answer(client, code, a, 0, "SECRETANSWER0")  # even the right answer is refused
    assert r.status_code == 409 and r.get_json()["reason"] == "locked"
    assert r.get_json()["lockedUntil"] == clock.t + 1
    # the opponent is not locked
    assert answer(client, code, b, 0, "also wrong").get_json()["correct"] is False
    clock.tick(1)
    assert state(client, code, a)["duel"]["lockedUntil"] is None
    assert answer(client, code, a, 0, "SECRETANSWER0").get_json()["won"] is True


def test_nobody_answers_in_time_means_no_point(client, clock, fake):
    code, a, b = started_duel(client, clock)
    clock.tick(19_999)
    assert state(client, code, a)["question"]["index"] == 0
    clock.tick(1)
    s = state(client, code, a)
    assert s["duel"]["results"][0]["winnerId"] is None and s["duel"]["results"][0]["timeMs"] == 20_000
    assert set(s["duel"]["scores"].values()) == {0}
    r = answer(client, code, a, 0, "SECRETANSWER0")
    assert r.status_code == 409 and "Time ran out" in r.get_json()["error"]
    clock.tick(duel.REVEAL_MS)
    assert state(client, code, b)["question"]["index"] == 1


def test_server_catches_up_after_several_missed_deadlines(client, clock, fake):
    code, a, b = started_duel(client, clock, count=3)
    clock.tick(10 * 60_000)  # nobody polled for ten minutes
    s = state(client, code, a)
    assert s["room"]["status"] == "ended" and len(s["duel"]["results"]) == 3
    assert s["duel"]["winnerId"] is None  # 0 - 0 is a draw


def test_duel_ends_with_a_winner(client, clock, fake):
    code, a, b = started_duel(client, clock, count=3)
    a_id, _ = ids(client, code, a)
    for i in range(3):
        clock.tick(1000)
        winner = a if i < 2 else b
        assert answer(client, code, winner, i, f"SECRETANSWER{i}").get_json()["won"]
        if i < 2:
            clock.tick(duel.REVEAL_MS)
    s = state(client, code, b)
    assert s["room"]["status"] == "ended" and s["duel"]["winnerId"] == a_id
    assert [r["winnerName"] for r in s["duel"]["results"]] == ["Ana", "Ana", "Ben"]
    assert [r["timeMs"] for r in s["duel"]["results"]] == [1000, 1000, 1000]


def test_duel_state_never_contains_an_open_questions_answer(client, clock, fake):
    code, a, b = started_duel(client, clock, count=3)

    def leaked(token, open_indexes):
        text = json.dumps(state(client, code, token))
        return [i for i in open_indexes if f"SECRETANSWER{i}" in text]

    # lobby-to-countdown-to-running: nothing leaks
    assert leaked(a, [0, 1, 2]) == [] and leaked(b, [0, 1, 2]) == []
    answer(client, code, a, 0, "wrong")  # a wrong answer reveals nothing
    assert leaked(a, [0, 1, 2]) == []
    clock.tick(500)
    answer(client, code, b, 0, "SECRETANSWER0")
    # question 0 is over: its answer may be shown, the others not
    assert leaked(a, [1, 2]) == [] and "SECRETANSWER0" in json.dumps(state(client, code, a))


def test_typing_indicator_shows_only_to_the_opponent_for_three_seconds(client, clock, fake):
    code, a, b = started_duel(client, clock)
    r = client.post(f"/api/rooms/{code}/typing", json={"where": "answer", "text": "SECRET"}, headers=H(a))
    assert r.status_code == 200
    s_b = state(client, code, b)
    assert s_b["duel"]["opponent"]["typingAnswer"] is True
    assert s_b["duel"]["opponent"]["typingChat"] is False
    assert "SECRET\"" not in json.dumps(s_b)  # what was typed is never stored or sent
    assert state(client, code, a)["duel"]["opponent"]["typingAnswer"] is False
    clock.tick(2999)
    assert state(client, code, b)["duel"]["opponent"]["typingAnswer"] is True
    clock.tick(1)
    assert state(client, code, b)["duel"]["opponent"]["typingAnswer"] is False
    client.post(f"/api/rooms/{code}/typing", json={"where": "chat"}, headers=H(a))
    assert state(client, code, b)["duel"]["opponent"]["typingChat"] is True
    assert client.post(f"/api/rooms/{code}/typing", json={"where": "x"}, headers=H(a)).status_code == 400


def test_chat_length_and_rate_limits(client, clock, fake):
    code, a = make_duel(client)
    b = join(client, code, "Ben")

    def say(token, text):
        return client.post(f"/api/rooms/{code}/chat", json={"text": text}, headers=H(token))

    assert say(a, "x" * 200).status_code == 200
    clock.tick(1000)
    r = say(a, "x" * 201)
    assert r.status_code == 400 and "200" in r.get_json()["error"]
    for bad in ("", "   ", None, 42):
        assert say(a, bad).status_code == 400
    assert say(a, "Good luck!").status_code == 200
    clock.tick(999)
    r = say(a, "too fast")
    assert r.status_code == 429 and r.get_json()["reason"] == "rate_limited"
    assert say(b, "Thanks!").status_code == 200  # the limit is per player
    clock.tick(1)
    assert say(a, "<b>not bold</b>").status_code == 200
    msgs = state(client, code, b)["duel"]["messages"]
    assert [m["text"] for m in msgs] == ["x" * 200, "Good luck!", "Thanks!", "<b>not bold</b>"]
    assert [m["name"] for m in msgs] == ["Ana", "Ana", "Ben", "Ana"]
    # chat also works during and after the game, and sending clears the chat "typing..."
    ready(client, code, a); ready(client, code, b)
    clock.tick(duel.COUNTDOWN_MS + 1000)
    client.post(f"/api/rooms/{code}/typing", json={"where": "chat"}, headers=H(b))
    assert say(b, "gl").status_code == 200
    assert state(client, code, a)["duel"]["opponent"]["typingChat"] is False


def test_chat_history_is_capped(client, clock):
    code, a = make_duel(client)
    for i in range(duel.CHAT_HISTORY + 5):
        clock.tick(1000)
        client.post(f"/api/rooms/{code}/chat", json={"text": f"m{i}"}, headers=H(a))
    msgs = state(client, code, a)["duel"]["messages"]
    assert len(msgs) == duel.CHAT_HISTORY and msgs[-1]["text"] == f"m{duel.CHAT_HISTORY + 4}"


def test_chat_and_ready_are_duel_only(client, fake):
    t = teacher(client)
    code = make_room(client, t)
    p = join(client, code, "Ana")
    for path, body in (("chat", {"text": "hi"}), ("ready", {}), ("typing", {"where": "chat"}), ("rematch", {})):
        r = client.post(f"/api/rooms/{code}/{path}", json=body, headers=H(p))
        assert r.status_code == 400 and r.get_json()["reason"] == "wrong_mode"


def test_rematch_goes_back_to_the_ready_lobby_with_new_questions(client, clock, monkeypatch):
    calls = []

    def numbered(cipher_ids, count, direction="encrypt", rnd=None):
        calls.append(count)
        return [{**q, "answer": f"ROUND{len(calls)}Q{i}"} for i, q in
                enumerate(fake_questions(cipher_ids, count, direction))]

    monkeypatch.setattr(qmod, "generate", numbered)
    code, a, b = started_duel(client, clock, count=1)
    assert client.post(f"/api/rooms/{code}/rematch", headers=H(a)).status_code == 409  # not over yet
    answer(client, code, a, 0, "ROUND1Q0")
    assert state(client, code, a)["room"]["status"] == "ended"
    client.post(f"/api/rooms/{code}/chat", json={"text": "Rematch?"}, headers=H(a))

    assert client.post(f"/api/rooms/{code}/rematch", headers=H(b)).status_code == 200
    s = state(client, code, a)
    assert s["room"]["status"] == "lobby" and s["room"]["round"] == 1
    assert [p["ready"] for p in s["players"]] == [False, False]
    assert set(s["duel"]["scores"].values()) == {0} and s["duel"]["results"] == []
    assert [m["text"] for m in s["duel"]["messages"]] == ["Rematch?"]  # chat history is kept
    ready(client, code, a); ready(client, code, b)
    clock.tick(duel.COUNTDOWN_MS)
    assert answer(client, code, a, 0, "ROUND1Q0").get_json()["correct"] is False
    clock.tick(duel.LOCK_MS)
    assert answer(client, code, b, 0, "ROUND2Q0").get_json()["won"] is True
    assert len(calls) == 2


def test_leaving_the_lobby_frees_the_seat(client, clock, fake):
    code, a = make_duel(client)
    b = join(client, code, "Ben")
    ready(client, code, a)
    assert client.post(f"/api/rooms/{code}/leave", headers=H(b)).status_code == 200
    assert client.get(f"/api/rooms/{code}/state", headers=H(b)).status_code == 403
    s = state(client, code, a)
    assert [p["name"] for p in s["players"]] == ["Ana"] and s["players"][0]["ready"] is False
    c = join(client, code, "Cy")  # the seat is free again
    ready(client, code, a); ready(client, code, c)
    assert client.post(f"/api/rooms/{code}/leave", headers=H(c)).status_code == 409  # countdown


def test_old_database_files_get_the_new_column(tmp_path, clock):
    import sqlite3
    path = str(tmp_path / "old.sqlite3")
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE questions (room_id INTEGER, round INTEGER, idx INTEGER, data TEXT, "
                 "winner_player_id INTEGER, closed_at INTEGER, PRIMARY KEY (room_id, round, idx))")
    conn.commit(); conn.close()
    app = create_app()
    app.config["ROOMS_DB"] = path
    app.test_client().post("/api/rooms/teacher")
    cols = {r[1] for r in sqlite3.connect(path).execute("PRAGMA table_info(questions)")}
    assert "opened_at" in cols


# ============================================================ ASSIGNMENTS ===
def make_assignment(client, t, **over):
    body = {"title": "Homework 1", "ciphers": ["caesar"], "count": 4, "direction": "encrypt", **over}
    r = client.post("/api/rooms/assignments", json=body, headers=H(t))
    assert r.status_code == 200, r.get_json()
    return r.get_json()


def test_assignment_generation_with_steps_for_the_answer_key(client):
    t = teacher(client)
    a = make_assignment(client, t, ciphers=sorted(load_ciphers()), count=10)
    assert a["title"] == "Homework 1" and a["saved"] is False and len(a["questions"]) == 10
    for q in a["questions"]:
        assert q["kind"] == "final" and q["direction"] == "encrypt"
        assert q["answer"] and q["steps"] and q["keyText"] and q["source"]


@pytest.mark.parametrize("cipher_id", sorted(load_ciphers()))
def test_assignment_decrypt_questions_work_for_every_cipher(client, cipher_id):
    t = teacher(client)
    a = make_assignment(client, t, ciphers=[cipher_id], count=5, direction="decrypt")
    cipher = load_ciphers()[cipher_id]
    for q in a["questions"]:
        assert q["direction"] == "decrypt" and "Decrypt" in q["prompt"]
        # the answer really is the decryption of the ciphertext shown on the sheet
        key = cipher.validate_key(q["rawKey"])
        assert cipher.decrypt(q["source"], key).output == q["answer"]


def test_mixed_direction_gives_both_kinds(client):
    a = make_assignment(client, teacher(client), count=30, direction="mixed")
    assert {q["direction"] for q in a["questions"]} == {"encrypt", "decrypt"}


def test_regenerate_one_question_only(client):
    t = teacher(client)
    a = make_assignment(client, t, count=4)
    url = f"/api/rooms/assignments/{a['id']}/questions/2/regenerate"
    b = client.post(url, headers=H(t)).get_json()
    assert [q["prompt"] for i, q in enumerate(b["questions"]) if i != 2] == \
           [q["prompt"] for i, q in enumerate(a["questions"]) if i != 2]
    old, new = a["questions"][2], b["questions"][2]
    assert (old["source"], old["keyText"]) != (new["source"], new["keyText"])
    # switch that one question to decrypt
    c = client.post(url, json={"direction": "decrypt"}, headers=H(t)).get_json()
    assert c["questions"][2]["direction"] == "decrypt" and c["questions"][1]["direction"] == "encrypt"
    assert client.post(url, json={"direction": "mixed"}, headers=H(t)).status_code == 400
    assert client.post(f"/api/rooms/assignments/{a['id']}/questions/9/regenerate",
                       headers=H(t)).status_code == 404


def test_save_list_and_reopen(client):
    t = teacher(client)
    a = make_assignment(client, t)
    make_assignment(client, t, title="Draft never saved")
    assert client.get("/api/rooms/assignments", headers=H(t)).get_json()["assignments"] == []
    r = client.patch(f"/api/rooms/assignments/{a['id']}", json={"title": "Week 2", "saved": True},
                     headers=H(t)).get_json()
    assert r["title"] == "Week 2" and r["saved"] is True
    listed = client.get("/api/rooms/assignments", headers=H(t)).get_json()["assignments"]
    assert [(x["id"], x["title"], x["count"]) for x in listed] == [(a["id"], "Week 2", 4)]
    again = client.get(f"/api/rooms/assignments/{a['id']}", headers=H(t)).get_json()
    assert again["questions"] == a["questions"]
    assert client.patch(f"/api/rooms/assignments/{a['id']}", json={"title": "x" * 61},
                        headers=H(t)).status_code == 400


def test_assignments_belong_to_their_teacher(client):
    t, other = teacher(client), teacher(client)
    a = make_assignment(client, t)
    for method, url in (("get", f"/api/rooms/assignments/{a['id']}"),
                        ("patch", f"/api/rooms/assignments/{a['id']}"),
                        ("post", f"/api/rooms/assignments/{a['id']}/questions/0/regenerate")):
        assert getattr(client, method)(url, json={}, headers=H(other)).status_code == 404
        assert getattr(client, method)(url, json={}).status_code == 401
    assert client.get("/api/rooms/assignments/99999", headers=H(t)).status_code == 404
    assert client.post("/api/rooms/assignments", json={"ciphers": ["caesar"]}).status_code == 401


@pytest.mark.parametrize("over, words", [
    ({"ciphers": []}, "at least one cipher"),
    ({"ciphers": ["nope"]}, "Unknown cipher"),
    ({"count": 31}, "from 1 to 30"),
    ({"direction": "sideways"}, "Direction must be"),
])
def test_assignment_validation(client, over, words):
    body = {"title": "T", "ciphers": ["caesar"], "count": 3, "direction": "encrypt", **over}
    r = client.post("/api/rooms/assignments", json=body, headers=H(teacher(client)))
    assert r.status_code == 400 and words in r.get_json()["error"]
