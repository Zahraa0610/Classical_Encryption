"""Affine cipher: C = (a*P + b) mod 26, P = a^-1 * (C - b) mod 26.

The key is {"a": int, "b": int}.

Key rule (explained to the student in every error message):
- a and b must be whole numbers from 0 to 25. Letters are counted modulo 26, so a
  number outside that range would only be a disguised copy of one inside it
  (27 acts like 1, -1 acts like 25); we ask for the plain 0-25 value instead of
  silently converting it.
- a must also have no common factor with 26 (1, 3, 5, 7, 9, 11, 15, 17, 19, 21, 23, 25),
  otherwise two plaintext letters would land on the same ciphertext letter and
  decryption would be impossible (a has no inverse mod 26).
"""
import math
import random
from collections import Counter

from flask import Blueprint, jsonify, request

from core.mathx import gcd, mod_inverse
from core.text import extract_letters, rebuild, to_char
from core.types import TRACE_LIMIT, CipherModule, CipherResult, InvalidKey, Step

VALID_A = [a for a in range(1, 26) if gcd(a, 26) == 1]  # 1,3,5,7,9,11,15,17,19,21,23,25
VALID_A_TEXT = ", ".join(map(str, VALID_A))


def _as_int(value, name):
    """Turn a key field into an int, or raise InvalidKey with a student-friendly message."""
    if value is None or (isinstance(value, str) and value.strip() == ""):
        raise InvalidKey(f"The key needs two numbers, a and b; {name} is missing. "
                         f"Type a whole number from 0 to 25.")
    if isinstance(value, bool):
        raise InvalidKey(f"{name} must be a whole number from 0 to 25.")
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise InvalidKey(f"{name} must be a whole number from 0 to 25 (you entered '{value}').")
    if not math.isfinite(number) or not number.is_integer():
        raise InvalidKey(f"{name} must be a whole number, not {value}. "
                         f"Each letter is a whole number 0-25, so the key must be too.")
    return int(number)


def _check_range(value, name):
    if not 0 <= value <= 25:
        raise InvalidKey(
            f"{name} must be between 0 and 25 (you entered {value}). Letters are counted "
            f"modulo 26, so {name} = {value} would act exactly like {name} = {value % 26}; "
            f"please type {value % 26} instead.")


def _mod_words(raw, result):
    """Explain 'raw mod 26 = result' in words, including the negative case."""
    if raw >= 0:
        return f"the remainder after dividing {raw} by 26 is {result}"
    times = (result - raw) // 26
    how = "once" if times == 1 else f"{times} times"
    return f"{raw} is negative, so add 26 {how}: {raw} + {26 * times} = {result}"


def _closing_steps(steps, text, letters, verb):
    """Extra explanation steps: a text without letters, or a text longer than the trace."""
    if not letters:
        shown = text if len(text) <= 40 else text[:40] + "..."
        steps.append(Step(len(steps), f"No letters to {verb}",
                          "The text has no letters A-Z. Spaces, digits, punctuation and line "
                          "breaks are never changed, so the output is exactly the input.",
                          input=shown, output=shown))
    elif len(letters) > TRACE_LIMIT:
        rest = len(letters) - TRACE_LIMIT
        steps.append(Step(len(steps), "The remaining letters",
                          f"Only the first {TRACE_LIMIT} letters are shown step by step. The other "
                          f"{rest} letters were {verb}ed with exactly the same formula, so the full "
                          f"output above is complete.",
                          input=f"{rest} more letters", output="same formula"))


class Affine(CipherModule):
    id = "affine"
    name = "Affine"
    summary = "Multiply each letter's number by a, add b, and wrap around mod 26."

    def validate_key(self, raw):
        if not isinstance(raw, dict):
            raise InvalidKey('The key needs two numbers, a and b, for example {"a": 5, "b": 8}.')
        a = _as_int(raw.get("a"), "a")
        b = _as_int(raw.get("b"), "b")
        _check_range(a, "a")
        _check_range(b, "b")
        if a == 0:
            raise InvalidKey(
                f"a = 0 does not work: 0 x P is always 0, so every letter would become the same "
                f"letter and the message could not be decrypted. Choose a from: {VALID_A_TEXT}.")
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
                    f"Each letter is a number (A = 0, B = 1, ... Z = 25). a = {a} and 26 have no "
                    f"common factor (gcd = 1), so every letter gets its own ciphertext letter "
                    f"and the cipher can be reversed.",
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
                    f"{_mod_words(raw, c)}, which is the letter {to_char(c)}.",
                    input=to_char(p), output=to_char(c),
                    formula=f"C = ({a} x {p} + {b}) mod 26 = {raw} mod 26 = {c} -> {to_char(c)}",
                    state={"P": p, "a": a, "b": b, "aP+b": raw, "C": c},
                    quizzable=True))
        _closing_steps(steps, text, letters, "encrypt")
        return CipherResult(rebuild(template, out), steps)

    def decrypt(self, text, key):
        a, b = key
        inv = mod_inverse(a, 26)
        letters, template = extract_letters(text)
        product = a * inv
        steps = [
            self._key_step(a, b),
            Step(1, "Find the inverse of a",
                 f"Decryption must undo 'multiply by {a}'. We cannot divide in mod 26 arithmetic, "
                 f"so we multiply by the inverse a^-1 instead: the number with {a} x a^-1 = 1 (mod 26). "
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
                    f"{to_char(c)} is number {c}. Subtract b = {b} to get {diff}, then multiply by "
                    f"a^-1 = {inv} to get {raw}; {_mod_words(raw, p)}, which is the letter {to_char(p)}.",
                    input=to_char(c), output=to_char(p),
                    formula=f"P = {inv} x ({c} - {b}) mod 26 = {raw} mod 26 = {p} -> {to_char(p)}",
                    state={"C": c, "b": b, "a_inverse": inv, "C-b": diff, "P": p},
                    quizzable=True))
        _closing_steps(steps, text, letters, "decrypt")
        return CipherResult(rebuild(template, out), steps)


module = Affine()


# ---------------------------------------------------------------- crack ---
PREVIEW_CHARS = 120
SHORT_TEXT = 50  # below this many letters, frequency counts are not trustworthy
KEYS_TRIED = len(VALID_A) * 26  # 312


def _letter(value, name):
    if value is None or (isinstance(value, str) and value.strip() == ""):
        raise InvalidKey(f"Enter the {name} assumed plaintext letter (A-Z), for example "
                         f"{'E' if name == 'first' else 'T'}.")
    if not isinstance(value, str) or len(value.strip()) != 1 or not value.strip().isalpha() \
            or not value.strip().isascii():
        raise InvalidKey(f"The {name} assumed letter must be a single letter A-Z "
                         f"(you entered '{value}').")
    return ord(value.strip().upper()) - 65


def _ties(ranked):
    """Warnings when the top two places are decided by a tie (broken alphabetically)."""
    top = [n for n, c in ranked if c == ranked[0][1]]
    if len(top) >= 2:
        names = ", ".join(to_char(n) for n in top)
        return [f"{names} are tied for most frequent ({ranked[0][1]} times each). We took them in "
                f"alphabetical order ({to_char(top[0])} first, {to_char(top[1])} second), so the order "
                f"is a guess: if no preview reads like real words, use Swap letters or paste a "
                f"longer ciphertext."]
    second = [n for n, c in ranked[1:] if c == ranked[1][1]]
    if len(second) >= 2:
        names = ", ".join(to_char(n) for n in second)
        return [f"Second place is a tie between {names} ({ranked[1][1]} times each). We used "
                f"{to_char(second[0])} (alphabetical order); if no preview reads like real words, "
                f"try a longer ciphertext."]
    return []


def _solving(p1, p2, c1, c2):
    """Explain in words how the subtracted equation a x d = e (mod 26) is solved."""
    d, e = (p1 - p2) % 26, (c1 - c2) % 26
    g = gcd(d, 26)
    lines = []
    if g == 1:
        inv_d = mod_inverse(d, 26)
        a0 = (e * inv_d) % 26
        lines.append(f"{d} has an inverse mod 26 ({d} x {inv_d} mod 26 = 1), so multiply both sides "
                     f"by {inv_d}: a = {e} x {inv_d} mod 26 = {a0}.")
        if gcd(a0, 26) == 1:
            b0 = (c1 - a0 * p1) % 26
            lines.append(f"Put a = {a0} back into the first equation: "
                         f"b = {c1} - {a0} x {p1} mod 26 = {b0}.")
        else:
            lines.append(f"But a = {a0} shares a factor with 26, so it is not a valid affine key: "
                         f"the assumed letters do not match this ciphertext.")
    else:
        lines.append(f"{d} shares the factor {g} with 26, so we cannot divide by it.")
        if e % g:
            lines.append(f"The right side {e} is not a multiple of {g}, while a x {d} always is, "
                         f"so no value of a can work.")
        else:
            lines.append("More than one value of a can fit, so every one of them must be checked.")
    lines.append(f"To be sure, we also tried all {KEYS_TRIED} valid keys "
                 f"(12 choices of a x 26 choices of b) against both equations.")
    return lines


def crack(text: str, first: str = "E", second: str = "T") -> dict:
    """Frequency attack. Assume the plaintext letters `first` and `second` are the two
    most frequent ones, match them to the two most frequent ciphertext letters, and try
    all 312 keys to find those that send first -> top1 and second -> top2."""
    if not isinstance(text, str):
        raise InvalidKey("The ciphertext must be text.")
    p1, p2 = _letter(first, "first"), _letter(second, "second")
    if p1 == p2:
        raise InvalidKey(f"You entered {to_char(p1)} for both assumed letters. Pick two different "
                         f"letters, for example E and T.")
    letters, _ = extract_letters(text)
    if not letters:
        if text.strip() == "":
            raise InvalidKey("Paste a ciphertext first.")
        raise InvalidKey("The ciphertext has no letters A-Z to count. Paste the encrypted message.")
    counts = Counter(letters)
    if len(counts) < 2:
        raise InvalidKey(f"The ciphertext only uses one letter ({to_char(letters[0])}). The attack "
                         f"needs at least two different letters to match with {to_char(p1)} and "
                         f"{to_char(p2)}.")

    total = len(letters)
    # most frequent first; ties broken alphabetically so the result is predictable
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    frequencies = [{"letter": to_char(n), "count": c, "percent": round(100 * c / total, 1)}
                   for n, c in ranked]
    c1, c2 = ranked[0][0], ranked[1][0]

    warnings = []
    if total < SHORT_TEXT:
        warnings.append(f"Only {total} letters. Letter frequencies in short texts are unreliable, so "
                        f"the most common letters may not really be {to_char(p1)} and {to_char(p2)}. "
                        f"Try a longer ciphertext or other assumed letters.")
    warnings += _ties(ranked)

    equations = [
        f"{to_char(p1)} -> {to_char(c1)}:  a x {p1} + b = {c1} (mod 26)",
        f"{to_char(p2)} -> {to_char(c2)}:  a x {p2} + b = {c2} (mod 26)",
        f"subtract:  a x {(p1 - p2) % 26} = {(c1 - c2) % 26} (mod 26)",
    ]

    candidates = []
    for a in VALID_A:
        for b in range(26):
            if (a * p1 + b) % 26 == c1 and (a * p2 + b) % 26 == c2:
                candidates.append({
                    "a": a, "b": b, "aInverse": mod_inverse(a, 26),
                    "preview": module.decrypt(text[:PREVIEW_CHARS], (a, b)).output,
                })

    pair = f"{to_char(p1)} -> {to_char(c1)} and {to_char(p2)} -> {to_char(c2)}"
    if candidates:
        verb = "maps" if len(candidates) == 1 else "map"
        message = (f"Tried all {KEYS_TRIED} valid keys; {len(candidates)} of them {verb} {pair}. "
                   f"Read the previews: the one that looks like real words is the key.")
    else:
        message = (f"None of the {KEYS_TRIED} valid keys maps {pair}. The guess is probably "
                   f"wrong: try swapping the two letters, or assume different letters.")

    return {"ok": True, "totalLetters": total, "frequencies": frequencies,
            "assumed": [to_char(p1), to_char(p2)], "observed": [to_char(c1), to_char(c2)],
            "equations": equations, "solving": _solving(p1, p2, c1, c2),
            "candidates": candidates, "message": message, "warnings": warnings,
            "keysTried": KEYS_TRIED}


blueprint = Blueprint("affine", __name__, url_prefix="/api/ciphers/affine")


@blueprint.post("/crack")
def crack_endpoint():
    body = request.get_json(silent=True)
    if body is None:
        body = {}
    if not isinstance(body, dict):
        return jsonify({"ok": False, "error": 'Send JSON like {"text": "...", "first": "E", "second": "T"}.'}), 400
    text = body.get("text")
    try:
        return jsonify(crack("" if text is None else text, body.get("first", "E"), body.get("second", "T")))
    except InvalidKey as e:
        return jsonify({"ok": False, "error": str(e)}), 400


module.blueprint = blueprint
