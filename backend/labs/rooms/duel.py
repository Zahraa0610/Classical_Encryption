"""Duel: a 1 v 1 race for two players, no professor needed.

Flow:  lobby --(both Ready)--> countdown (3 s) --> running --> ended --(Rematch)--> lobby
Each question is a race: the first correct answer wins the point and both move on after a
short reveal. A wrong answer locks that player out for 2 seconds. If nobody is right
within the question time, nobody scores. All times come from the server clock.
"""
import json

from flask import jsonify

from . import db as store
from . import questions as qmod
from .common import (REFRESHERS, Problem, add_player, as_int, blueprint, body, clean_answer,
                     clean_ciphers, clean_name, clean_title, end_room, load_room, new_code,
                     question_index, reload, require_player, room_questions, settings,
                     store_questions)

COUNTDOWN_MS = 3000   # 3-2-1 before the first question
REVEAL_MS = 2000      # pause after each question showing who won and the answer
LOCK_MS = 2000        # lockout after a wrong answer
TYPING_MS = 3000      # "typing..." shows for 3 s after the last keystroke ping
CHAT_MAX = 200
CHAT_GAP_MS = 1000    # at most one chat message per second per player
CHAT_HISTORY = 50
QUICK_MESSAGES = ("Good luck!", "Nice one!", "Good game!", "Rematch?")


def _require_duel(room):
    if room["mode"] != "duel":
        raise Problem("This only works in a duel.", 400, "wrong_mode")


# ---------------------------------------------------------------- creating ---
def create(db, data) -> dict:
    """Either player can create a duel; the creator joins it straight away."""
    name = clean_name(data.get("name"))
    s = {"ciphers": clean_ciphers(data.get("ciphers")),
         "count": as_int(data.get("count", 7), "Number of questions", 1, 20),
         "questionTimeS": as_int(data.get("questionTimeS", 30), "Seconds per question", 10, 120)}
    title = clean_title(data.get("title"), f"{name}'s duel")
    code = new_code(db)
    db.execute("INSERT INTO rooms (code, mode, title, teacher_id, settings, created_at) "
               "VALUES (?, 'duel', ?, NULL, ?, ?)", (code, title, json.dumps(s), store.now_ms()))
    room = db.execute("SELECT * FROM rooms WHERE code = ?", (code,)).fetchone()
    return add_player(db, room, name)


# ------------------------------------------------------------- lazy clock ---
def _close(db, room, idx, opened, closed, winner_id=None):
    db.execute("UPDATE questions SET winner_player_id = ?, opened_at = ?, closed_at = ? "
               "WHERE room_id = ? AND round = ? AND idx = ?",
               (winner_id, opened, closed, room["id"], room["round"], idx))


def _advance(db, room, idx, closed):
    """After question idx closed at `closed`: next question after the reveal, or the end."""
    if idx + 1 >= settings(room)["count"]:
        return end_room(db, room, closed)
    db.execute("UPDATE rooms SET current_q = ?, q_started_at = ? WHERE id = ?",
               (idx + 1, closed + REVEAL_MS, room["id"]))
    return reload(db, room)


def refresh(db, room):
    now = store.now_ms()
    if room["status"] == "countdown" and now >= room["starts_at"]:
        db.execute("UPDATE rooms SET status = 'running' WHERE id = ?", (room["id"],))
        room = reload(db, room)
    limit = 1000 * settings(room)["questionTimeS"]
    # nobody answered in time: close with no point (loop in case several deadlines passed)
    while room["status"] == "running" and now >= room["q_started_at"] + limit:
        deadline = room["q_started_at"] + limit
        _close(db, room, room["current_q"], room["q_started_at"], deadline)
        room = _advance(db, room, room["current_q"], deadline)
    return room


REFRESHERS["duel"] = refresh


# ----------------------------------------------------------------- answers ---
def answer(db, room, player, data):
    """Called by the shared /answer endpoint for duel rooms."""
    given = clean_answer(data.get("answer"))
    index = question_index(data.get("index"))
    if room["status"] in ("lobby", "countdown"):
        raise Problem("The duel has not started yet.", 409, "not_started")
    if room["status"] == "ended":
        raise Problem("The duel is over.", 409, "ended")
    now = store.now_ms()
    if index < room["current_q"]:
        row = db.execute("SELECT p.name FROM questions q LEFT JOIN players p ON p.id = q.winner_player_id "
                         "WHERE q.room_id = ? AND q.round = ? AND q.idx = ?",
                         (room["id"], room["round"], index)).fetchone()
        who = row["name"] if row and row["name"] else None
        raise Problem(f"Too late: {who} answered first." if who else "Time ran out for that question.",
                      409, "too_late")
    if index != room["current_q"] or now < room["q_started_at"]:
        raise Problem("Wait for the next question.", 409, "wrong_question")
    if player["locked_until"] > now:
        raise Problem("Locked after a wrong answer. Wait a moment.", 409, "locked",
                      lockedUntil=player["locked_until"])

    q = room_questions(db, room)[index]
    if qmod.normalize(given) != qmod.normalize(q["answer"]):
        locked = now + LOCK_MS
        db.execute("UPDATE players SET locked_until = ? WHERE id = ?", (locked, player["id"]))
        return {"ok": True, "index": index, "correct": False, "lockedUntil": locked}

    opened = room["q_started_at"]
    _close(db, room, index, opened, now, player["id"])
    db.execute("INSERT INTO answers (player_id, round, idx, given, correct, time_ms, answered_at) "
               "VALUES (?, ?, ?, ?, 1, ?, ?)",
               (player["id"], room["round"], index, given.strip(), now - opened, now))
    _advance(db, room, index, now)
    return {"ok": True, "index": index, "correct": True, "won": True}


# ---------------------------------------------------------------- endpoints ---
@blueprint.post("/<code>/ready")
def ready(code):
    want = bool(body().get("ready", True))
    with store.transaction() as db:
        room = load_room(db, code)
        _require_duel(room)
        player = require_player(db, room)
        if room["status"] != "lobby":
            raise Problem("The duel has already started.", 409, "started")
        db.execute("UPDATE players SET ready = ? WHERE id = ?", (int(want), player["id"]))
        players = db.execute("SELECT ready FROM players WHERE room_id = ?", (room["id"],)).fetchall()
        if len(players) == 2 and all(p["ready"] for p in players):
            s = settings(room)
            try:
                qs = qmod.generate(s["ciphers"], s["count"])
            except qmod.QuestionError as e:
                raise Problem(str(e), 409, "no_questions")
            store_questions(db, room, qs)
            starts = store.now_ms() + COUNTDOWN_MS
            db.execute("UPDATE rooms SET status = 'countdown', starts_at = ?, current_q = 0, "
                       "q_started_at = ?, ends_at = NULL, ended_at = NULL WHERE id = ?",
                       (starts, starts, room["id"]))
            db.execute("UPDATE players SET locked_until = 0, typing_answer_at = 0 WHERE room_id = ?",
                       (room["id"],))
    return jsonify({"ok": True})


@blueprint.post("/<code>/typing")
def typing(code):
    where = body().get("where")
    if where not in ("answer", "chat"):
        raise Problem("where must be 'answer' or 'chat'.")
    column = "typing_answer_at" if where == "answer" else "typing_chat_at"
    with store.transaction() as db:
        room = load_room(db, code)
        _require_duel(room)
        player = require_player(db, room)
        # only the moment is stored, never what was typed
        db.execute(f"UPDATE players SET {column} = ? WHERE id = ?", (store.now_ms(), player["id"]))
    return jsonify({"ok": True})


@blueprint.post("/<code>/chat")
def chat(code):
    text = body().get("text")
    if not isinstance(text, str) or not text.strip():
        raise Problem("Type a message first.")
    text = text.strip()
    if len(text) > CHAT_MAX:
        raise Problem(f"Messages can be at most {CHAT_MAX} characters.")
    with store.transaction() as db:
        room = load_room(db, code)
        _require_duel(room)
        player = require_player(db, room)
        now = store.now_ms()
        if now - player["last_chat_at"] < CHAT_GAP_MS:
            raise Problem("One message per second, please.", 429, "rate_limited")
        db.execute("INSERT INTO messages (room_id, player_id, text, created_at) VALUES (?, ?, ?, ?)",
                   (room["id"], player["id"], text, now))
        db.execute("UPDATE players SET last_chat_at = ?, typing_chat_at = 0 WHERE id = ?",
                   (now, player["id"]))
    return jsonify({"ok": True})


@blueprint.post("/<code>/rematch")
def rematch(code):
    with store.transaction() as db:
        room = load_room(db, code)
        _require_duel(room)
        require_player(db, room)
        if room["status"] != "ended":
            raise Problem("The duel is not over yet.", 409, "not_ended")
        db.execute("UPDATE rooms SET status = 'lobby', round = round + 1, current_q = 0, "
                   "q_started_at = NULL, starts_at = NULL, ends_at = NULL, ended_at = NULL "
                   "WHERE id = ?", (room["id"],))
        db.execute("UPDATE players SET ready = 0, locked_until = 0, typing_answer_at = 0 "
                   "WHERE room_id = ?", (room["id"],))
    return jsonify({"ok": True})


# -------------------------------------------------------------------- state ---
def state(db, room, me, players, board, questions, out):
    """Add the duel part of the room state. Answers only for questions that are closed."""
    now = store.now_ms()
    s = settings(room)
    count, limit = s["count"], 1000 * s["questionTimeS"]
    names = {p["id"]: p["name"] for p in players}
    opponent = next((p for p in players if p["id"] != me["id"]), None)
    closed = db.execute("SELECT idx, winner_player_id, opened_at, closed_at FROM questions "
                        "WHERE room_id = ? AND round = ? AND closed_at IS NOT NULL ORDER BY idx",
                        (room["id"], room["round"])).fetchall()
    scores = {str(p["id"]): 0 for p in players}
    results = []
    for r in closed:
        if r["winner_player_id"] is not None:
            scores[str(r["winner_player_id"])] = scores.get(str(r["winner_player_id"]), 0) + 1
        q = questions[r["idx"]]
        results.append({"index": r["idx"], "prompt": q["prompt"], "cipherName": q["cipherName"],
                        "answer": q["answer"], "winnerId": r["winner_player_id"],
                        "winnerName": names.get(r["winner_player_id"]),
                        "timeMs": r["closed_at"] - r["opened_at"]})
    running = room["status"] == "running"
    open_now = running and now >= room["q_started_at"]
    messages = db.execute("SELECT * FROM (SELECT id, player_id, text, created_at FROM messages "
                          "WHERE room_id = ? ORDER BY id DESC LIMIT ?) ORDER BY id",
                          (room["id"], CHAT_HISTORY)).fetchall()
    winner_id = None
    if room["status"] == "ended" and len(players) == 2:
        a, b = (scores[str(p["id"])] for p in players)
        winner_id = players[0]["id"] if a > b else players[1]["id"] if b > a else None

    out["duel"] = {
        "questionTimeS": s["questionTimeS"], "count": count,
        "currentQ": room["current_q"], "startsAt": room["starts_at"],
        "nextAt": room["q_started_at"] if running and not open_now else None,
        "deadline": room["q_started_at"] + limit if open_now else None,
        "scores": scores, "results": results, "winnerId": winner_id,
        "lockedUntil": me["locked_until"] if me["locked_until"] > now else None,
        "opponent": None if opponent is None else {
            "id": opponent["id"], "name": opponent["name"], "ready": bool(opponent["ready"]),
            "typingAnswer": open_now and now - opponent["typing_answer_at"] < TYPING_MS,
            "typingChat": now - opponent["typing_chat_at"] < TYPING_MS,
        },
        "messages": [{"id": m["id"], "fromId": m["player_id"], "name": names.get(m["player_id"], "?"),
                      "text": m["text"], "at": m["created_at"]} for m in messages],
        "quickMessages": list(QUICK_MESSAGES),
    }
    if open_now:
        out["question"] = {**qmod.public(questions[room["current_q"]], room["current_q"]),
                           "startedAt": room["q_started_at"], "deadline": room["q_started_at"] + limit}
