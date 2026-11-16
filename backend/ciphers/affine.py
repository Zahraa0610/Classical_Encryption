"""Affine cipher: C = (a*P + b) mod 26, P = a^-1 * (C - b) mod 26.

The key is {"a": int, "b": int}. `a` must be coprime with 26, otherwise two
plaintext letters would land on the same ciphertext letter and decryption
would be impossible (a has no inverse mod 26).
"""
import random

from core.mathx import gcd, mod_inverse
from core.text import extract_letters, rebuild, to_char
from core.types import TRACE_LIMIT, CipherModule, CipherResult, InvalidKey, Step

VALID_A = [a for a in range(1, 26) if gcd(a, 26) == 1]  # 1,3,5,7,9,11,15,17,19,21,23,25
VALID_A_TEXT = ", ".join(map(str, VALID_A))


def _as_int(value, name):
    if isinstance(value, bool):
        raise InvalidKey(f"'{name}' must be a whole number.")
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise InvalidKey(f"'{name}' must be a whole number.")
    if not number.is_integer():
        raise InvalidKey(f"'{name}' must be a whole number, not {value}.")
    return int(number)


class Affine(CipherModule):
    id = "affine"
    name = "Affine"
    summary = "Multiply each letter's number by a, add b, and wrap around mod 26."

    def validate_key(self, raw):
        if not isinstance(raw, dict) or "a" not in raw or "b" not in raw:
            raise InvalidKey('The key needs two numbers, a and b, for example {"a": 5, "b": 8}.')
        a = _as_int(raw["a"], "a")
        b = _as_int(raw["b"], "b")
        if not 0 <= b <= 25:
            raise InvalidKey(f"b must be between 0 and 25 (you entered {b}).")
        a %= 26
        if gcd(a, 26) != 1:
            raise InvalidKey(
                f"a = {a} does not work: it shares the factor {gcd(a, 26)} with 26, so two "
                f"different letters would encrypt to the same letter and the message could "
                f"not be decrypted. Choose a from: {VALID_A_TEXT}.")
        return a, b

    def random_key(self):
        return {"a": random.choice(VALID_A), "b": random.randint(0, 25)}

    def details(self, key):
        a, b = key
        return {"a": a, "b": b, "a_inverse": mod_inverse(a, 26),
                "plain": "ABCDEFGHIJKLMNOPQRSTUVWXYZ",
                "cipher": "".join(to_char(a * p + b) for p in range(26))}

    def _key_step(self, a, b):
        return Step(0, "Check the key",
                    f"a = {a} and 26 have no common factor (gcd = 1), so every letter gets "
                    f"its own ciphertext letter and the cipher can be reversed.",
                    input=f"a = {a}, b = {b}", output="valid",
                    formula=f"gcd({a}, 26) = 1", state={"a": a, "b": b})

    def encrypt(self, text, key):
        a, b = key
        letters, template = extract_letters(text)
        steps = [self._key_step(a, b)]
        out = []
        for i, p in enumerate(letters):
            raw = a * p + b
            c = raw % 26
            out.append(c)
            if i < TRACE_LIMIT:
                steps.append(Step(
                    len(steps), f"Encrypt letter {to_char(p)}",
                    f"{to_char(p)} is number {p}. Multiply by a = {a} and add b = {b} to get {raw}; "
                    f"the remainder after dividing by 26 is {c}, which is the letter {to_char(c)}.",
                    input=to_char(p), output=to_char(c),
                    formula=f"C = ({a} x {p} + {b}) mod 26 = {raw} mod 26 = {c} -> {to_char(c)}",
                    state={"P": p, "a": a, "b": b, "aP+b": raw, "C": c},
                    quizzable=True))
        return CipherResult(rebuild(template, out), steps)

    def decrypt(self, text, key):
        a, b = key
        inv = mod_inverse(a, 26)
        letters, template = extract_letters(text)
        product = a * inv
        steps = [
            self._key_step(a, b),
            Step(1, "Find the inverse of a",
                 f"To undo 'multiply by {a}' we need the number a^-1 with {a} x a^-1 = 1 (mod 26). "
                 f"That number is {inv}, because {a} x {inv} = {product} = {product // 26} x 26 + 1.",
                 input=str(a), output=str(inv),
                 formula=f"a^-1 = {a}^-1 mod 26 = {inv}   (check: {a} x {inv} mod 26 = 1)",
                 state={"a": a, "a_inverse": inv, "product": product},
                 quizzable=True),
        ]
        out = []
        for i, c in enumerate(letters):
            diff = c - b
            raw = inv * diff
            p = raw % 26
            out.append(p)
            if i < TRACE_LIMIT:
                steps.append(Step(
                    len(steps), f"Decrypt letter {to_char(c)}",
                    f"{to_char(c)} is number {c}. Subtract b = {b} to get {diff}, multiply by "
                    f"a^-1 = {inv} to get {raw}; that is {p} mod 26, the letter {to_char(p)}.",
                    input=to_char(c), output=to_char(p),
                    formula=f"P = {inv} x ({c} - {b}) mod 26 = {raw} mod 26 = {p} -> {to_char(p)}",
                    state={"C": c, "b": b, "a_inverse": inv, "C-b": diff, "P": p},
                    quizzable=True))
        return CipherResult(rebuild(template, out), steps)


module = Affine()
