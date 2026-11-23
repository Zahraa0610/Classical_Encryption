"""Birthday probabilities and a bounded collision search on truncated SHA-256."""
from dataclasses import asdict
import hashlib
import math
import secrets

from flask import Blueprint, jsonify, request

from core.types import TRACE_LIMIT, Step


blueprint = Blueprint("birthday", __name__, url_prefix="/api/labs/birthday")
MAX_ATTEMPTS = 100_000


def collision_probability(draws, possibilities):
    """Exact independent, uniform-draw model; stable even for small probabilities."""
    if draws > possibilities:
        return 1.0
    return -math.expm1(sum(math.log1p(-i / possibilities) for i in range(1, draws)))


def prediction(bits):
    possibilities = 1 << bits
    return {"bits": bits, "possibilities": possibilities,
            "predicted_attempts_50": math.sqrt(2 * math.log(2) * possibilities)}


def truncated_hash(message, bits):
    digest = hashlib.sha256(message.encode("utf-8")).digest()
    # Keep exactly the first n bits, including sizes not divisible by four/eight.
    return int.from_bytes(digest, "big") >> (256 - bits)


def find_collision(bits, max_attempts=MAX_ATTEMPTS):
    info = prediction(bits)
    seen = {}
    prefix = secrets.token_hex(8)
    width = (bits + 3) // 4
    steps = [Step(0, "Choose a shortened hash",
                  "SHA-256 produces 256 bits. This experiment keeps only the first n bits, making collisions practical to observe.",
                  str(bits), str(info["possibilities"]), "N = 2^n; k₅₀ ≈ sqrt(2 ln(2) N)",
                  {"bits": bits, "possibilities": info["possibilities"]})]
    for attempt in range(1, max_attempts + 1):
        # A counter guarantees every message differs, even if the random prefix repeats.
        message = f"cipherlab-{prefix}-{attempt}"
        value = truncated_hash(message, bits)
        short_hash = f"{value:0{width}x}"
        previous = seen.get(value)
        if attempt <= TRACE_LIMIT or previous is not None:
            steps.append(Step(len(steps), f"Hash attempt {attempt}",
                              "A stored hash matches a different message: a collision was found." if previous is not None
                              else "Hash a new message, keep the first n bits, and check the table. Store this hash because it has not appeared before.",
                              message, short_hash, "hₙ(m) = first n bits of SHA-256(m)",
                              {"attempt": attempt, "message": message, "hash": short_hash,
                               "hash_value": value, "stored_hashes": len(seen)}))
        if previous is not None:
            messages = [previous, message]
            steps.append(Step(len(steps), "Compare the colliding messages",
                              "Two different messages have the same shortened hash. Their full SHA-256 hashes need not match.",
                              "\n".join(messages), short_hash, "m₁ ≠ m₂, but hₙ(m₁) = hₙ(m₂)",
                              {"message_1": previous, "message_2": message, "hash": short_hash, "attempts": attempt}))
            return {"ok": True, **info, "messages": messages, "hash": short_hash,
                    "hash_value": value, "full_hashes": [hashlib.sha256(m.encode()).hexdigest() for m in messages],
                    "attempts": attempt, "probability_at_attempts": collision_probability(attempt, info["possibilities"]),
                    "trace_limit": TRACE_LIMIT, "omitted_attempts": max(0, attempt - TRACE_LIMIT - 1),
                    "steps": [asdict(step) for step in steps]}
        seen[value] = message
    return {"ok": False, **info, "attempts": max_attempts,
            "error": "No collision within the search limit. Run the experiment again.",
            "steps": [asdict(step) for step in steps]}


def _integer_body(field, lower, upper):
    body = request.get_json(silent=True)
    value = body.get(field) if isinstance(body, dict) else None
    if type(value) is not int or not lower <= value <= upper:
        raise ValueError(f"{field.capitalize()} must be a whole number between {lower} and {upper}.")
    return value


@blueprint.post("/probability")
def probability_endpoint():
    try:
        people = _integer_body("people", 0, 366)
    except ValueError as error:
        return jsonify({"ok": False, "error": str(error)}), 400
    return jsonify({"ok": True, "people": people, "probability": collision_probability(people, 365),
                    "pairs": people * (people - 1) // 2,
                    "curve": [{"people": k, "probability": collision_probability(k, 365)} for k in range(101)]})


@blueprint.post("/predict")
def prediction_endpoint():
    try:
        bits = _integer_body("bits", 8, 24)
    except ValueError as error:
        return jsonify({"ok": False, "error": str(error)}), 400
    return jsonify({"ok": True, **prediction(bits)})


@blueprint.post("/attack")
def attack_endpoint():
    try:
        bits = _integer_body("bits", 8, 24)
    except ValueError as error:
        return jsonify({"ok": False, "error": str(error)}), 400
    result = find_collision(bits)
    return jsonify(result), 200 if result["ok"] else 503
