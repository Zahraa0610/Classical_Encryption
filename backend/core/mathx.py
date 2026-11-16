"""Shared number theory helpers."""


def gcd(a: int, b: int) -> int:
    a, b = abs(a), abs(b)
    while b:
        a, b = b, a % b
    return a


def extended_gcd(a: int, b: int):
    """Return (g, x, y, rows) with a*x + b*y = g.
    rows is the full table, one dict per line: {q, r, s, t}."""
    r0, r1, s0, s1, t0, t1 = a, b, 1, 0, 0, 1
    rows = [{"q": None, "r": r0, "s": s0, "t": t0}, {"q": None, "r": r1, "s": s1, "t": t1}]
    while r1 != 0:
        q = r0 // r1
        r0, r1 = r1, r0 - q * r1
        s0, s1 = s1, s0 - q * s1
        t0, t1 = t1, t0 - q * t1
        rows.append({"q": q, "r": r1, "s": s1, "t": t1})
    return r0, s0, t0, rows


def mod_inverse(a: int, m: int):
    """Inverse of a modulo m, or None if it does not exist."""
    if m <= 1:
        return None
    g, x, _, _ = extended_gcd(a % m, m)
    return x % m if g == 1 else None
