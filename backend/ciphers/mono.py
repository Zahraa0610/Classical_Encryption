"""Mono-alphabetic substitution cipher.

The key is a 26-letter string: the i-th letter of the key replaces the i-th
letter of the plain alphabet (key[0] replaces A, key[1] replaces B, ...).
"""
import random
import string

from core.text import extract_letters, rebuild, to_char
from core.types import TRACE_LIMIT, CipherModule, CipherResult, InvalidKey, Step

PLAIN = string.ascii_uppercase


class Mono(CipherModule):
    id = "mono"
    name = "Mono-alphabetic"
    summary = "Replace every letter with another letter using a scrambled 26-letter alphabet."

    def validate_key(self, raw):
        """Rule: 26 letters, each A-Z exactly once. Lower case is accepted (made upper case)
        and spaces are ignored, so "qwer tyui ..." is fine. Anything else is explained."""
        if isinstance(raw, dict):
            raw = raw.get("alphabet")
        if not isinstance(raw, str):
            raise InvalidKey("The key must be a text of 26 letters, for example QWERTYUIOPASDFGHJKLZXCVBNM.")
        key = "".join(raw.split()).upper()  # ignore spaces, accept lower case
        if not key:
            raise InvalidKey("The key is empty. Type 26 letters, each used once, "
                             "for example QWERTYUIOPASDFGHJKLZXCVBNM, or press Random key.")
        bad = sorted({ch for ch in key if ch not in PLAIN})
        if bad:
            raise InvalidKey(f"The key may only contain letters A-Z (lower case and spaces are fine). "
                             f"Remove: {' '.join(bad)}.")
        problems = []
        repeated = sorted({ch for ch in key if key.count(ch) > 1})
        missing = [ch for ch in PLAIN if ch not in key]
        if repeated:
            problems.append(f"repeated: {', '.join(repeated)}")
        if missing:
            problems.append(f"missing: {', '.join(missing)}")
        if len(key) != 26 or problems:
            if len(key) < 26:
                size = f"It is too short: {len(key)} letters instead of 26"
            elif len(key) > 26:
                size = f"It is too long: {len(key)} letters instead of 26"
            else:
                size = "It has 26 letters, but not all different"
            raise InvalidKey(f"The key must use each of the 26 letters exactly once, so that every "
                             f"letter has exactly one partner and decryption can be undone. "
                             f"{size} ({'; '.join(problems)}).")
        return key

    def random_key(self):
        letters = list(PLAIN)
        random.shuffle(letters)
        return "".join(letters)

    def details(self, key):
        return {"plain": PLAIN, "cipher": key}

    def _run(self, text, key, encrypting):
        letters, template = extract_letters(text)
        if encrypting:
            table = [ord(ch) - 65 for ch in key]          # plain number -> cipher number
            steps = [Step(0, "Build the mapping table",
                          "Write the plain alphabet above the key. Each plain letter is "
                          "replaced by the key letter written under it. Only letters change; "
                          "spaces, digits and punctuation are copied as they are.",
                          input=key, output=f"{PLAIN} -> {key}",
                          state={"plain": PLAIN, "cipher": key})]
        else:
            table = [0] * 26                               # cipher number -> plain number
            for p, ch in enumerate(key):
                table[ord(ch) - 65] = p
            inverse = "".join(to_char(n) for n in table)
            steps = [Step(0, "Build the reverse table",
                          "To decrypt we read the table upwards: find the ciphertext letter "
                          "in the key row and take the plain letter above it.",
                          input=key, output=f"{PLAIN} -> {inverse}",
                          state={"cipher": PLAIN, "plain": inverse, "key": key})]

        out = []
        for i, n in enumerate(letters):
            m = table[n]
            out.append(m)
            if i < TRACE_LIMIT:
                a, b = to_char(n), to_char(m)
                if encrypting:
                    title = f"Encrypt letter {a}"
                    expl = f"Find {a} in the plain row; the key letter under it is {b}, so {a} becomes {b}."
                else:
                    title = f"Decrypt letter {a}"
                    expl = f"Find {a} in the key row; the plain letter above it is {b}, so {a} becomes {b}."
                steps.append(Step(len(steps), title, expl, input=a, output=b,
                                  formula=f"{a} -> {b}",
                                  state={"letter": a, "position": n, "result": b},
                                  quizzable=True))
        verb = "encrypt" if encrypting else "decrypt"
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
                              f"{rest} letters were {verb}ed with the same table, so the full output "
                              f"above is complete.",
                              input=f"{rest} more letters", output="same table"))
        return CipherResult(rebuild(template, out), steps)

    def encrypt(self, text, key):
        return self._run(text, key, True)

    def decrypt(self, text, key):
        return self._run(text, key, False)


module = Mono()
