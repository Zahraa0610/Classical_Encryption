"""DEMO cipher. It is the reference pattern for every real cipher, and the test
subject for Practice / Speed Test / StepViewer while real ciphers are being written.
Keep it until the final integration; it can be hidden from the menu at the end."""
import random

from core.text import extract_letters, rebuild, to_char
from core.types import TRACE_LIMIT, CipherModule, CipherResult, InvalidKey, Step


class Caesar(CipherModule):
    id = "caesar"
    name = "Caesar (demo)"
    summary = "Shift every letter by a fixed number of places."

    def validate_key(self, raw):
        try:
            shift = int(raw["shift"]) if isinstance(raw, dict) else int(raw)
        except (TypeError, ValueError, KeyError):
            raise InvalidKey("The key must be a whole number between 0 and 25.")
        if not 0 <= shift <= 25:
            raise InvalidKey("The shift must be between 0 and 25.")
        return shift

    def random_key(self):
        return {"shift": random.randint(1, 25)}

    def details(self, key):
        return {"shift": key, "alphabet": "".join(to_char(i + key) for i in range(26))}

    def _run(self, text, shift, sign):
        letters, template = extract_letters(text)
        word = "Encrypt" if sign == 1 else "Decrypt"
        op = "+" if sign == 1 else "-"
        steps = [Step(0, "Read the key", f"Every letter moves {shift} places "
                      f"{'forward' if sign == 1 else 'back'} in the alphabet.",
                      input=str(shift), output=str(shift), state={"shift": shift})]
        out = []
        for i, p in enumerate(letters):
            c = (p + sign * shift) % 26
            out.append(c)
            if i < TRACE_LIMIT:
                steps.append(Step(len(steps), f"{word} letter {to_char(p)}",
                                  f"{to_char(p)} is number {p}. Shifting by {shift} gives {c}, which is {to_char(c)}.",
                                  input=to_char(p), output=to_char(c),
                                  formula=f"({p} {op} {shift}) mod 26 = {c} -> {to_char(c)}",
                                  state={"letter_number": p, "shift": shift, "result_number": c},
                                  quizzable=True))
        return CipherResult(rebuild(template, out), steps)

    def encrypt(self, text, key):
        return self._run(text, key, 1)

    def decrypt(self, text, key):
        return self._run(text, key, -1)


module = Caesar()
