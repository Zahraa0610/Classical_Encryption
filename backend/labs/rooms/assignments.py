"""Printable assignments for the professor: generate, regenerate one question, save, list.

Each question asks to encrypt or decrypt a whole word, so the answer key can show the
cipher's full worked trace. Assignments belong to the teacher token that created them.
"""
import json
import random

from flask import jsonify

from . import db as store
from . import questions as qmod
from .common import Problem, as_int, blueprint, body, clean_ciphers, clean_title, teacher

DIRECTIONS = ("encrypt", "decrypt", "mixed")


def _direction(raw, allow_mixed=True) -> str:
    allowed = DIRECTIONS if allow_mixed else DIRECTIONS[:2]
    if raw not in allowed:
        raise Problem(f"Direction must be one of: {', '.join(allowed)}.")
    return raw


def _make(pool, direction, rnd) -> dict:
    """One assignment question. 'mixed' picks encrypt or decrypt at random per question."""
    chosen = rnd.choice(("encrypt", "decrypt")) if direction == "mixed" else direction
    try:
        return qmod.make_question(pool, rnd, chosen, kind="final")
    except qmod.QuestionError as e:
        raise Problem(str(e), 409, "no_questions")


def _load(db, assignment_id):
    """The assignment, if it exists and belongs to the caller (their account, or a guest's token)."""
    t = teacher(db)
    row = db.execute("SELECT * FROM assignments WHERE id = ?", (assignment_id,)).fetchone()
    if row is None or row["teacher_id"] != t["id"]:
        # same answer for "missing" and "not yours", so ids cannot be probed
        raise Problem("There is no such assignment in your account or this browser.", 404, "not_found")
    return row


def _json(row) -> dict:
    return {"ok": True, "id": row["id"], "title": row["title"], "saved": bool(row["saved"]),
            "settings": json.loads(row["settings"]), "questions": json.loads(row["questions"]),
            "createdAt": row["created_at"], "updatedAt": row["updated_at"]}


@blueprint.post("/assignments")
def create_assignment():
    data = body()
    s = {"ciphers": clean_ciphers(data.get("ciphers")),
         "count": as_int(data.get("count", 10), "Number of questions", 1, 30),
         "direction": _direction(data.get("direction", "encrypt"))}
    title = clean_title(data.get("title"), "Cipher assignment")
    with store.transaction() as db:
        t = teacher(db)  # check the token before doing any work
        pool = qmod.cipher_pool(s["ciphers"])
        rnd = random.Random()
        questions = [_make(pool, s["direction"], rnd) for _ in range(s["count"])]
        now = store.now_ms()
        cur = db.execute("INSERT INTO assignments (teacher_id, title, settings, questions, saved, "
                         "created_at, updated_at) VALUES (?, ?, ?, ?, 0, ?, ?)",
                         (t["id"], title, json.dumps(s), json.dumps(questions), now, now))
        return jsonify(_json(db.execute("SELECT * FROM assignments WHERE id = ?", (cur.lastrowid,)).fetchone()))


@blueprint.get("/assignments")
def list_assignments():
    with store.transaction() as db:
        t = teacher(db)
        rows = db.execute("SELECT id, title, settings, updated_at FROM assignments "
                          "WHERE teacher_id = ? AND saved = 1 ORDER BY updated_at DESC LIMIT 100",
                          (t["id"],)).fetchall()
        return jsonify({"ok": True, "assignments": [
            {"id": r["id"], "title": r["title"], "count": json.loads(r["settings"])["count"],
             "updatedAt": r["updated_at"]} for r in rows]})


@blueprint.get("/assignments/<int:assignment_id>")
def get_assignment(assignment_id):
    with store.transaction() as db:
        return jsonify(_json(_load(db, assignment_id)))


@blueprint.patch("/assignments/<int:assignment_id>")
def update_assignment(assignment_id):
    data = body()
    with store.transaction() as db:
        row = _load(db, assignment_id)
        title = clean_title(data["title"], "Cipher assignment") if "title" in data else row["title"]
        saved = bool(data["saved"]) if "saved" in data else bool(row["saved"])
        db.execute("UPDATE assignments SET title = ?, saved = ?, updated_at = ? WHERE id = ?",
                   (title, int(saved), store.now_ms(), assignment_id))
        return jsonify(_json(_load(db, assignment_id)))


@blueprint.post("/assignments/<int:assignment_id>/questions/<int:index>/regenerate")
def regenerate_question(assignment_id, index):
    """Replace one question. Optional body {"direction": "encrypt"|"decrypt"} switches it."""
    data = body()
    with store.transaction() as db:
        row = _load(db, assignment_id)
        s = json.loads(row["settings"])
        questions = json.loads(row["questions"])
        if not 0 <= index < len(questions):
            raise Problem(f"Question {index + 1} does not exist.", 404, "no_question")
        direction = (_direction(data["direction"], allow_mixed=False) if "direction" in data
                     else questions[index]["direction"])
        try:
            pool = qmod.cipher_pool(s["ciphers"])
        except qmod.QuestionError as e:
            raise Problem(str(e), 409, "no_questions")
        old = questions[index]
        rnd = random.Random()
        new = _make(pool, direction, rnd)
        for _ in range(5):  # try not to give back the very same question
            if (new["cipherId"], new["source"], new["keyText"]) != (old["cipherId"], old["source"], old["keyText"]):
                break
            new = _make(pool, direction, rnd)
        questions[index] = new
        db.execute("UPDATE assignments SET questions = ?, updated_at = ? WHERE id = ?",
                   (json.dumps(questions), store.now_ms(), assignment_id))
        return jsonify(_json(_load(db, assignment_id)))
