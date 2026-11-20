"""Shared endpoints (create, join, state, answer) and the Competition mode.

Every request (except creating a teacher token) carries a secret token in the
X-Room-Token header: a teacher token for the professor, a player token for a student.
The server checks it, checks every answer and measures time with its own clock.
Mode-specific endpoints live in their own modules (duel.py, ...).
"""
import json

from flask import jsonify

from . import db as store
from . import duel
from . import questions as qmod
from .common import (MAX_PLAYERS, MODES, REFRESHERS, Problem, add_player, as_int,  # noqa: F401
                     blueprint, body, clean_answer, clean_ciphers, clean_name, clean_title,
                     end_room, leaderboard, load_room, new_code, question_index, rank,
                     require_host, require_player, room_questions, settings, store_questions,
                     teacher, who)


# ------------------------------------------------------- competition clock ---
def _competition_refresh(db, room):
    """End the room once its time limit has passed."""
    if room["status"] == "running" and room["ends_at"] and store.now_ms() >= room["ends_at"]:
        return end_room(db, room, room["ends_at"])
    return room


REFRESHERS["competition"] = _competition_refresh


# -------------------------------------------------------------- endpoints ---
@blueprint.post("/teacher")
def create_teacher():
    secret = store.new_token()
    with store.transaction() as db:
        db.execute("INSERT INTO teachers (token_hash, created_at) VALUES (?, ?)",
                   (store.hash_token(secret), store.now_ms()))
    return jsonify({"ok": True, "teacherToken": secret})


@blueprint.post("/create")
def create_room():
    data = body()
    mode = data.get("mode", "competition")
    if mode not in MODES:
        raise Problem(f"Unknown room mode '{mode}'. Available: {', '.join(MODES)}.")
    if mode == "duel":  # no professor needed: the creator becomes player 1
        with store.transaction() as db:
            return jsonify(duel.create(db, data))

    title = clean_title(data.get("title"), "CipherLab competition")
    s = {"ciphers": clean_ciphers(data.get("ciphers")),
         "count": as_int(data.get("count", 10), "Number of questions", 1, 30),
         "timeLimitS": 60 * as_int(data.get("timeLimitMin", 10), "Time limit (minutes)", 1, 60)}
    with store.transaction() as db:
        t = teacher(db)
        code = new_code(db)
        db.execute("INSERT INTO rooms (code, mode, title, teacher_id, settings, created_at) "
                   "VALUES (?, ?, ?, ?, ?, ?)",
                   (code, mode, title, t["id"], json.dumps(s), store.now_ms()))
    return jsonify({"ok": True, "code": code, "title": title, "mode": mode})


@blueprint.get("/mine")
def my_rooms():
    with store.transaction() as db:
        t = teacher(db)
        rows = db.execute(
            "SELECT r.*, (SELECT COUNT(*) FROM players p WHERE p.room_id = r.id) AS n "
            "FROM rooms r WHERE teacher_id = ? ORDER BY created_at DESC LIMIT 50",
            (t["id"],)).fetchall()
        out = []
        for row in rows:
            r = REFRESHERS.get(row["mode"], lambda _db, x: x)(db, row)
            out.append({"code": r["code"], "title": r["title"], "mode": r["mode"],
                        "status": r["status"], "players": row["n"], "createdAt": r["created_at"]})
        return jsonify({"ok": True, "rooms": out})


@blueprint.post("/<code>/join")
def join(code):
    name = clean_name(body().get("name"))
    with store.transaction() as db:
        return jsonify(add_player(db, load_room(db, code), name))


@blueprint.post("/<code>/start")
def start(code):
    with store.transaction() as db:
        room = load_room(db, code)
        require_host(db, room)
        if room["status"] != "lobby":
            raise Problem("This room has already started.", 409, "started")
        players = db.execute("SELECT id FROM players WHERE room_id = ?", (room["id"],)).fetchall()
        if not players:
            raise Problem("Wait until at least one student has joined.", 409, "empty")
        s = settings(room)
        try:
            qs = qmod.generate(s["ciphers"], s["count"])
        except qmod.QuestionError as e:
            raise Problem(str(e), 409, "no_questions")
        store_questions(db, room, qs)
        now = store.now_ms()
        db.execute("UPDATE rooms SET status = 'running', starts_at = ?, ends_at = ? WHERE id = ?",
                   (now, now + 1000 * s["timeLimitS"], room["id"]))
        db.execute("UPDATE players SET current_idx = 0, current_started_at = ? WHERE room_id = ?",
                   (now, room["id"]))
    return jsonify({"ok": True})


@blueprint.post("/<code>/end")
def end(code):
    with store.transaction() as db:
        room = load_room(db, code)
        require_host(db, room)
        if room["status"] != "ended":
            end_room(db, room, store.now_ms())
    return jsonify({"ok": True})


@blueprint.post("/<code>/kick")
def kick(code):
    player_id = body().get("playerId")
    with store.transaction() as db:
        room = load_room(db, code)
        require_host(db, room)
        if room["status"] != "lobby":
            raise Problem("Players can only be removed while the room is in the lobby.", 409, "started")
        cur = db.execute("DELETE FROM players WHERE id = ? AND room_id = ?", (player_id, room["id"]))
        if cur.rowcount == 0:
            raise Problem("That player is not in this room.", 404, "no_player")
    return jsonify({"ok": True})


@blueprint.post("/<code>/leave")
def leave(code):
    """A player leaves while still in the lobby, freeing their name (and a duel seat)."""
    with store.transaction() as db:
        room = load_room(db, code)
        player = require_player(db, room)
        if room["status"] != "lobby":
            raise Problem("You can only leave from the lobby.", 409, "started")
        db.execute("DELETE FROM players WHERE id = ?", (player["id"],))
        db.execute("UPDATE players SET ready = 0 WHERE room_id = ?", (room["id"],))
    return jsonify({"ok": True})


@blueprint.post("/<code>/answer")
def answer(code):
    data = body()
    with store.transaction() as db:
        room = load_room(db, code)
        player = require_player(db, room)
        if room["mode"] == "duel":
            return jsonify(duel.answer(db, room, player, data))
        return jsonify(_competition_answer(db, room, player, data))


def _competition_answer(db, room, player, data):
    given = clean_answer(data.get("answer"))
    if room["status"] == "ended":
        raise Problem("Time is up: this room has ended.", 409, "ended")
    if room["status"] != "running":
        raise Problem("The game has not started yet.", 409, "not_started")
    count = settings(room)["count"]
    index = question_index(data.get("index"))
    if index != player["current_idx"] or index >= count:
        raise Problem("That question is already answered. Showing your current question.",
                      409, "wrong_question")
    q = room_questions(db, room)[index]
    correct = qmod.normalize(given) == qmod.normalize(q["answer"])
    now = store.now_ms()
    db.execute("INSERT INTO answers (player_id, round, idx, given, correct, time_ms, answered_at) "
               "VALUES (?, ?, ?, ?, ?, ?, ?)",
               (player["id"], room["round"], index, given.strip(), int(correct),
                max(0, now - (player["current_started_at"] or now)), now))
    db.execute("UPDATE players SET current_idx = ?, current_started_at = ? WHERE id = ?",
               (index + 1, now, player["id"]))
    waiting = db.execute("SELECT COUNT(*) FROM players WHERE room_id = ? AND current_idx < ?",
                         (room["id"], count)).fetchone()[0]
    if waiting == 0:
        end_room(db, room, now)
    # only right/wrong: the correct answer is revealed when the room ends
    return {"ok": True, "index": index, "correct": correct, "finished": index + 1 >= count}


@blueprint.get("/<code>/state")
def state(code):
    with store.transaction() as db:
        room = load_room(db, code)
        role, me = who(db, room)
        return jsonify(build_state(db, room, role, me))


def build_state(db, room, role, me) -> dict:
    """Everything a client needs, for one poll. Answers only for questions that are over."""
    s = settings(room)
    count = s["count"]
    players = db.execute("SELECT * FROM players WHERE room_id = ? ORDER BY joined_at, id",
                         (room["id"],)).fetchall()
    board = leaderboard(db, room, players, count)
    out = {
        "ok": True, "now": store.now_ms(), "role": role,
        "room": {"code": room["code"], "title": room["title"], "mode": room["mode"],
                 "status": room["status"], "count": count, "timeLimitS": s.get("timeLimitS"),
                 "ciphers": s["ciphers"], "startsAt": room["starts_at"], "endsAt": room["ends_at"],
                 "endedAt": room["ended_at"], "round": room["round"]},
        "players": [{"id": p["id"], "name": p["name"], "ready": bool(p["ready"])} for p in players],
        "leaderboard": board,
    }
    started = room["status"] in ("countdown", "running", "ended")
    questions = room_questions(db, room) if started else []
    if role == "player":
        out["me"] = {"id": me["id"], "name": me["name"], "ready": bool(me["ready"])}

    if room["mode"] == "duel":
        duel.state(db, room, me, players, board, questions, out)
        return out

    # ---- competition
    mine = {}
    if role == "player":
        rows = db.execute("SELECT idx, given, correct, time_ms FROM answers WHERE player_id = ? "
                          "AND round = ? ORDER BY idx", (me["id"], room["round"])).fetchall()
        mine = {r["idx"]: r for r in rows}
        out["me"].update({
            "currentIdx": me["current_idx"], "finished": started and me["current_idx"] >= count,
            "answers": [{"index": i, "correct": bool(r["correct"]), "timeMs": r["time_ms"]}
                        for i, r in mine.items()]})
        if room["status"] == "running" and me["current_idx"] < count:
            out["question"] = {**qmod.public(questions[me["current_idx"]], me["current_idx"]),
                               "startedAt": me["current_started_at"]}
    if room["status"] == "ended":
        out["podium"] = board[:3]
        out["review"] = []
        for i, q in enumerate(questions):
            item = {**qmod.public(q, i), "answer": q["answer"]}
            if role == "player":
                r = mine.get(i)
                item["mine"] = {"given": r["given"], "correct": bool(r["correct"])} if r else None
            out["review"].append(item)
    return out
