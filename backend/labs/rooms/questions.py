"""Server-side question generation from the real cipher modules (no AI, no external API).

For each question: pick one of the chosen ciphers, ask it for a random key, take a short
random word, run the cipher, then ask either for one quizzable step's output or for the
final text. Works with any cipher in the registry because it only uses the contract
(random_key, validate_key, encrypt, decrypt, Step.quizzable).
"""
import json
import random
import re
from dataclasses import asdict

from core.registry import load_ciphers

WORDS = [
    "CAT", "DOG", "SUN", "KEY", "MAP", "BOX", "RED", "SEA", "CODE", "LOCK",
    "BOOK", "MOON", "STAR", "TREE", "FISH", "BIRD", "RAIN", "SNOW", "FIRE", "GOLD",
    "WORD", "LAMP", "DESK", "ROAD", "SHIP", "KING", "WOLF", "SAFE", "PATH", "GATE",
    "PLAN", "TIME", "NOTE", "CHAIR", "HOUSE", "APPLE", "RIVER", "CLOUD", "STONE", "LIGHT",
    "PAPER", "MUSIC", "TRAIN", "PLANT", "SMILE", "QUIET", "BRAVE", "SECRET", "CIPHER", "SIGNAL",
]

PUBLIC_FIELDS = ("cipherId", "cipherName", "kind", "direction", "source", "keyText",
                 "prompt", "stepInput", "hint")


class QuestionError(Exception):
    """Questions could not be generated; the message is shown to the professor."""


def normalize(answer) -> str:
    """Answers are compared ignoring upper/lower case and spaces around them."""
    return str(answer).strip().upper()


def format_key(key) -> str:
    """{"a": 5, "b": 8} -> "a = 5, b = 8"; strings and numbers as they are."""
    if isinstance(key, (str, int, float)):
        return str(key)
    if isinstance(key, dict):
        return ", ".join(f"{k} = {json.dumps(v) if isinstance(v, (dict, list)) else v}"
                         for k, v in key.items())
    return json.dumps(key)


def mask_formula(formula):
    """Hide the result part of a formula so it shows the method, not the answer.
    "C = (5 x 7 + 8) mod 26 = 43 mod 26 = 17 -> R" -> "C = (5 x 7 + 8) mod 26 = ?"
    "H -> I" -> "H -> ?" """
    if not formula:
        return None
    if "=" in formula:
        parts = formula.split("=")
        labelled = re.match(r"^\s*[A-Za-z][\w^\-]*\s*$", parts[0]) and len(parts) > 2
        kept = f"{parts[0]}={parts[1]}" if labelled else parts[0]
        return f"{kept.rstrip()} = ?"
    arrow = formula.rfind("->")
    if arrow > 0:
        return f"{formula[:arrow].rstrip()} -> ?"
    return None


def _build(cipher, rnd, direction, kind="any"):
    raw_key = cipher.random_key()
    key = cipher.validate_key(raw_key)
    word = rnd.choice(WORDS)
    encrypted = cipher.encrypt(word, key)
    if direction == "decrypt":
        source, result = encrypted.output, cipher.decrypt(encrypted.output, key)
    else:
        source, result = word, encrypted
    if not str(result.output).strip():
        raise QuestionError("empty output")

    quizzable = [s for s in result.steps if s.quizzable and str(s.output).strip()]
    verb = "Decrypt" if direction == "decrypt" else "Encrypt"
    base = {"cipherId": cipher.id, "cipherName": cipher.name, "direction": direction,
            "source": source, "keyText": format_key(raw_key), "rawKey": raw_key,
            "steps": [asdict(s) for s in result.steps], "fullAnswer": result.output}
    if kind != "final" and quizzable and rnd.random() < 0.5:
        step = rnd.choice(quizzable)
        return {**base, "kind": "step", "prompt": f"{step.title}: what is the result of this step?",
                "stepInput": step.input, "hint": mask_formula(step.formula), "answer": step.output}
    what = "plaintext" if direction == "decrypt" else "ciphertext"
    return {**base, "kind": "final", "prompt": f"{verb} {source}. What is the {what}?",
            "stepInput": None, "hint": mask_formula(quizzable[0].formula) if quizzable else None,
            "answer": result.output}


def make_question(pool, rnd=None, direction="encrypt", kind="any") -> dict:
    """One question from a random cipher of `pool`. A cipher that crashes (for example one
    that a teammate is still writing) is skipped, and another is tried.
    kind="final" always asks for the whole result (used by printable assignments)."""
    rnd = rnd or random.Random()
    problem = "no cipher selected"
    for _ in range(10):
        cipher = rnd.choice(pool)
        try:
            return _build(cipher, rnd, direction, kind)
        except Exception as e:  # noqa: BLE001 - any cipher bug must not break the room
            problem = f"{cipher.name}: {e}"
    raise QuestionError(f"Could not make a question ({problem}). Try other ciphers.")


def cipher_pool(cipher_ids) -> list:
    ciphers = load_ciphers()
    pool = [ciphers[c] for c in cipher_ids if c in ciphers]
    if not pool:
        raise QuestionError("None of the chosen ciphers exist any more.")
    return pool


def generate(cipher_ids, count, direction="encrypt", rnd=None) -> list[dict]:
    pool = cipher_pool(cipher_ids)
    rnd = rnd or random.Random()
    return [make_question(pool, rnd, direction) for _ in range(count)]


def public(question: dict, index: int) -> dict:
    """What a player may see while the question is open: never the answer or the steps."""
    return {"index": index, **{k: question.get(k) for k in PUBLIC_FIELDS}}
