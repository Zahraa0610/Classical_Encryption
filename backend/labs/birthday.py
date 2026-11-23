"""Bounded educational birthday search over truncated SHA-256 fingerprints."""
import hashlib
import math
import secrets

from flask import Blueprint, jsonify, request

blueprint = Blueprint("birthday", __name__, url_prefix="/api/labs/birthday")
MAX_ATTEMPTS = 20000


def fingerprint(message, bits):
    return int.from_bytes(hashlib.sha256(message.encode("utf-8")).digest(), "big") >> (256 - bits)


def search_collision(bits, limit, prefix="MISSION"):
    seen = {}
    samples = []
    nonce = secrets.token_hex(8)
    for index in range(1, limit + 1):
        message = f"{prefix}:{nonce}:{index}"
        value = fingerprint(message, bits)
        sample = {"attempt": index, "message": message, "fingerprint": format(value, f"0{bits}b")}
        if len(samples) < 12:
            samples.append(sample)
        previous = seen.get(value)
        if previous is not None:
            return {"found": True, "attempts": index, "unique": len(seen), "samples": samples,
                    "collision": {"first": previous, "second": sample}}
        seen[value] = sample
    return {"found": False, "attempts": limit, "unique": len(seen), "samples": samples, "collision": None}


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
    result = search_collision(bits, limit, prefix.strip())
    n = result["attempts"]
    return jsonify(ok=True, bits=bits, space=2 ** bits,
                   approximate50=math.ceil(math.sqrt(2 * (2 ** bits) * math.log(2))),
                   probabilityApprox=-math.expm1(-n * (n - 1) / (2 * (2 ** bits))), **result)
