"""Step-by-step Extended Euclidean modular inverse calculator."""
from flask import Blueprint, jsonify, request
from core.mathx import extended_gcd

blueprint = Blueprint("euclid", __name__, url_prefix="/api/tools/euclid")


@blueprint.post("/inverse")
def inverse():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify(ok=False, error="Send a JSON object with a and modulus."), 400
    a, modulus = body.get("a"), body.get("modulus")
    if type(a) is not int or abs(a) > 10 ** 12:
        return jsonify(ok=False, error="Enter an integer a between -10^12 and 10^12."), 400
    if type(modulus) is not int or not 2 <= modulus <= 10 ** 12:
        return jsonify(ok=False, error="Enter an integer modulus between 2 and 10^12."), 400
    # Positive remainder ensures a positive gcd, even for a negative input.
    reduced = a % modulus
    g, x, y_reduced, rows = extended_gcd(reduced, modulus)
    y = y_reduced - (a // modulus) * x
    return jsonify(ok=True, a=a, modulus=modulus, reduced=reduced, gcd=g, x=x, y=y,
                   inverse=x % modulus if g == 1 else None, rows=rows)
