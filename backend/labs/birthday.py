"""Bounded birthday lab; main's API fields are preserved and trace fields added."""
from dataclasses import asdict
import hashlib
import math
import secrets

from flask import Blueprint, jsonify, request
from core.types import TRACE_LIMIT, Step

blueprint = Blueprint("birthday", __name__, url_prefix="/api/labs/birthday")
MAX_ATTEMPTS = 20_000


def collision_probability(draws, possibilities):
    """Exact uniform independent-draw model, evaluated stably."""
    if draws > possibilities:
        return 1.0
    return -math.expm1(sum(math.log1p(-i / possibilities) for i in range(1, draws)))


def prediction(bits):
    possibilities = 1 << bits
    return {"bits": bits, "possibilities": possibilities,
            "predicted_attempts_50": math.sqrt(2 * math.log(2) * possibilities)}


def truncated_hash(message, bits):
    return int.from_bytes(hashlib.sha256(message.encode("utf-8")).digest(), "big") >> (256 - bits)


def fingerprint(message, bits):
    """Main's existing helper; keep exactly the first n bits."""
    return truncated_hash(message, bits)


def search_collision(bits, limit, prefix="MISSION"):
    """Main's bounded search, extended with a serialized educational trace."""
    seen, samples = {}, []
    nonce = secrets.token_hex(8)
    width = (bits + 3) // 4
    steps = [Step(0, "Choose a shortened hash",
                  "Keep only the first n bits of SHA-256. A smaller output space makes collisions practical to observe.",
                  str(bits), str(1 << bits), "N = 2^n; k50 ≈ sqrt(2 ln(2) N)",
                  {"bits": bits, "possibilities": 1 << bits, "attempt_limit": limit})]

    def finish(found, attempts, collision):
        omitted = max(0, attempts - TRACE_LIMIT - int(found))
        if omitted:
            steps.append(Step(len(steps), "Trace limit",
                              "The first attempts and the final outcome are shown. All intervening hashes were still checked.",
                              str(attempts), str(omitted), state={"omitted_attempts": omitted}))
        if found:
            first, second = collision["first"], collision["second"]
            steps.append(Step(len(steps), "Compare the colliding messages",
                              "Two different messages share the shortened hash. This does not imply their full SHA-256 hashes match.",
                              first["message"] + "\n" + second["message"], first["fingerprint"],
                              "m1 ≠ m2, but hn(m1) = hn(m2)",
                              {"message_1": first["message"], "message_2": second["message"],
                               "fingerprint": first["fingerprint"], "attempts": attempts}))
        else:
            steps.append(Step(len(steps), "Search limit reached",
                              "No pair matched within this run's budget. Increase the limit, shorten the hash, or try another run.",
                              str(limit), "No collision this time", state={"attempts": attempts, "stored_hashes": len(seen)}))
        return {"found": found, "attempts": attempts, "unique": len(seen), "samples": samples,
                "collision": collision, "trace_limit": TRACE_LIMIT, "omitted_attempts": omitted,
                "steps": [asdict(step) for step in steps]}

    for index in range(1, limit + 1):
        message = f"{prefix}:{nonce}:{index}"
        value = fingerprint(message, bits)
        sample = {"attempt": index, "message": message, "fingerprint": format(value, f"0{bits}b")}
        if len(samples) < 12:
            samples.append(sample)
        previous = seen.get(value)
        if index <= TRACE_LIMIT or previous is not None:
            steps.append(Step(len(steps), f"Hash attempt {index}",
                              "This shortened hash matches a stored hash from a different message: a collision was found." if previous is not None
                              else "Hash a unique message, keep the first n bits, and check the table. Store the hash because it has not appeared before.",
                              message, sample["fingerprint"], "hn(m) = first n bits of SHA-256(m)",
                              {"attempt": index, "message": message, "fingerprint": sample["fingerprint"],
                               "hash": f"{value:0{width}x}", "hash_value": value, "stored_hashes": len(seen)}))
        if previous is not None:
            return finish(True, index, {"first": previous, "second": sample})
        seen[value] = sample
    return finish(False, limit, None)


def _describe_result(result, bits):
    info = prediction(bits)
    count, space = result["attempts"], info["possibilities"]
    messages = [] if result["collision"] is None else [result["collision"][part]["message"] for part in ("first", "second")]
    value = None if not messages else int(result["collision"]["first"]["fingerprint"], 2)
    return {**info, **result, "space": space, "approximate50": math.ceil(info["predicted_attempts_50"]),
            "probabilityApprox": -math.expm1(-count * (count - 1) / (2 * space)),
            "probability_at_attempts": collision_probability(count, space), "messages": messages,
            "hash_value": value, "hash": None if value is None else f"{value:0{(bits + 3) // 4}x}",
            "full_hashes": [hashlib.sha256(message.encode("utf-8")).hexdigest() for message in messages]}


def find_collision(bits, max_attempts=MAX_ATTEMPTS):
    """Student 4's Python helper uses the same bounded search implementation."""
    data = _describe_result(search_collision(bits, max_attempts, "cipherlab"), bits)
    if not data["found"]:
        return {"ok": False, **data, "error": "No collision within the search limit. Run the experiment again."}
    return {"ok": True, **data}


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
        return jsonify(ok=False, error=str(error)), 400
    return jsonify(ok=True, people=people, probability=collision_probability(people, 365),
                   pairs=people * (people - 1) // 2,
                   curve=[{"people": k, "probability": collision_probability(k, 365)} for k in range(101)])


@blueprint.post("/predict")
def prediction_endpoint():
    try:
        bits = _integer_body("bits", 4, 24)
    except ValueError as error:
        return jsonify(ok=False, error=str(error)), 400
    return jsonify(ok=True, **prediction(bits))


@blueprint.post("/attack")
def attack():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify(ok=False, error="Send a JSON object with bits and maxAttempts."), 400
    bits = body.get("bits", 12)
    limit = body.get("maxAttempts", 5000)
    prefix = body.get("prefix", "MISSION")
    if type(bits) is not int or not 4 <= bits <= 24:
        return jsonify(ok=False, error="Fingerprint size must be a whole number from 4 to 24 bits."), 400
    if type(limit) is not int or not 2 <= limit <= MAX_ATTEMPTS:
        return jsonify(ok=False, error=f"Attempt limit must be a whole number from 2 to {MAX_ATTEMPTS}."), 400
    if not isinstance(prefix, str) or not 1 <= len(prefix.strip()) <= 60:
        return jsonify(ok=False, error="Use a message prefix of 1 to 60 characters."), 400
    return jsonify(ok=True, **_describe_result(search_collision(bits, limit, prefix.strip()), bits))
