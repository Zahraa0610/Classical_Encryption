"""Step-by-step Extended Euclidean modular inverse calculator.

POST /api/tools/euclid          {a, m}        -> steps (one per table row) + inverse
POST /api/tools/euclid/inverse  {a, modulus}  -> the raw table rows (kept for compatibility)
"""
from dataclasses import asdict

from flask import Blueprint, jsonify, request

from core.mathx import extended_gcd
from core.types import Step

blueprint = Blueprint("euclid", __name__, url_prefix="/api/tools/euclid")
LIMIT = 10 ** 12


def _read(body, modulus_key):
    """Validated (a, m) or an error message."""
    if not isinstance(body, dict):
        return None, f"Send a JSON object with a and {modulus_key}."
    a, m = body.get("a"), body.get(modulus_key)
    if type(a) is not int or abs(a) > LIMIT:
        return None, "Enter an integer a between -10^12 and 10^12."
    if type(m) is not int or not 2 <= m <= LIMIT:
        return None, f"Enter an integer {modulus_key} between 2 and 10^12."
    return (a, m), None


def solve(a: int, m: int) -> dict:
    """Run the table on (a mod m, m). Bezout coefficients are given for the original a."""
    reduced = a % m  # positive remainder keeps the gcd positive, even for a negative a
    g, x, y_reduced, rows = extended_gcd(reduced, m)
    y = y_reduced - (a // m) * x
    return {"a": a, "m": m, "reduced": reduced, "gcd": g, "x": x, "y": y,
            "inverse": x % m if g == 1 else None, "rows": rows}


def steps_for(result: dict) -> list[Step]:
    """One Step per table row. Every row keeps the invariant r = reduced*s + m*t."""
    a, m, reduced, rows = result["reduced"], result["m"], result["reduced"], result["rows"]
    steps = []
    for i, row in enumerate(rows):
        q, r, s, t = row["q"], row["r"], row["s"], row["t"]
        state = {"q": q if q is not None else "-", "r": r, "s": s, "t": t}
        check = f"{r} = {a} x ({s}) + {m} x ({t})"
        if i == 0:
            steps.append(Step(i, "Row 1: start with a", f"The first row holds the reduced a = {reduced} "
                              "with coefficients s = 1, t = 0.", str(reduced), str(r), check, state))
        elif i == 1:
            steps.append(Step(i, "Row 2: start with m", f"The second row holds the modulus m = {m} "
                              "with coefficients s = 0, t = 1.", str(m), str(r), check, state))
        else:
            p2, p1 = rows[i - 2], rows[i - 1]
            last = r == 0
            explanation = (f"q = floor({p2['r']} / {p1['r']}) = {q}. Subtract {q} times the previous row "
                           f"from the row before it. ")
            explanation += ("The remainder is 0, so the previous remainder is the gcd."
                            if last else "The new remainder is smaller, so we keep going.")
            formula = (f"r = {p2['r']} - {q} x {p1['r']} = {r};  s = {p2['s']} - {q} x {p1['s']} = {s};  "
                       f"t = {p2['t']} - {q} x {p1['t']} = {t}")
            steps.append(Step(i, f"Row {i + 1}: divide {p2['r']} by {p1['r']}", explanation,
                              f"{p2['r']}, {p1['r']}", str(r), formula, state, quizzable=True))
    return steps


def _message(result: dict) -> str:
    a, m, g = result["a"], result["m"], result["gcd"]
    if result["inverse"] is None:
        return f"No inverse because gcd({a}, {m}) = {g}, not 1."
    return f"The inverse of {a} modulo {m} is {result['inverse']}: {a} x {result['inverse']} = 1 (mod {m})."


@blueprint.post("")
def euclid():
    values, error = _read(request.get_json(silent=True), "m")
    if error:
        return jsonify(ok=False, error=error), 400
    result = solve(*values)
    return jsonify(ok=True, **result, message=_message(result),
                   steps=[asdict(s) for s in steps_for(result)])


@blueprint.post("/inverse")
def inverse():
    values, error = _read(request.get_json(silent=True), "modulus")
    if error:
        return jsonify(ok=False, error=error), 400
    result = solve(*values)
    result["modulus"] = result.pop("m")
    return jsonify(ok=True, **result)
