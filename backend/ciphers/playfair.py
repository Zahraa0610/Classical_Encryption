"""Playfair digraph cipher with a trace of matrix construction and pair rules."""
import random
import string

from core.text import extract_letters, rebuild, to_char
from core.types import TRACE_LIMIT, CipherModule, CipherResult, InvalidKey, Step

ALPHABET = "ABCDEFGHIKLMNOPQRSTUVWXYZ"  # I and J share one cell.
FILLER = "X"


def _clean_letters(value):
    return "".join(ch for ch in value.upper() if ch in string.ascii_uppercase).replace("J", "I")


def _make_matrix(key):
    sequence = []
    for ch in _clean_letters(key) + ALPHABET:
        if ch in ALPHABET and ch not in sequence:
            sequence.append(ch)
    matrix = [sequence[i:i + 5] for i in range(0, 25, 5)]
    positions = {ch: (r, c) for r, row in enumerate(matrix) for c, ch in enumerate(row)}
    key_cells = {(r, c) for r, row in enumerate(matrix) for c, ch in enumerate(row)
                 if ch in set(_clean_letters(key))}
    return matrix, positions, key_cells


def _prepare_pairs(letters):
    """Split normalized letters, inserting X between repeated pair letters and at the end."""
    pairs = []
    i = 0
    while i < len(letters):
        first = letters[i]
        if i + 1 >= len(letters):
            pairs.append((first, FILLER))
            i += 1
            continue
        second = letters[i + 1]
        if first == second:
            # X between identical letters; Q avoids an unbreakable XX pair.
            filler = "Q" if first == "X" else FILLER
            pairs.append((first, filler))
            i += 1
        else:
            pairs.append((first, second))
            i += 2
    return pairs


class Playfair(CipherModule):
    id = "playfair"
    name = "Playfair"
    summary = "Encrypt pairs of letters using positions in a key-built 5 by 5 matrix."

    def validate_key(self, raw):
        if isinstance(raw, dict):
            raw = raw.get("key", raw.get("keyword", ""))
        if not isinstance(raw, str) or not _clean_letters(raw):
            raise InvalidKey("Enter a word or sentence containing at least one letter A-Z.")
        return _clean_letters(raw)

    def random_key(self):
        return {"key": "PLAYFAIR EXAMPLE"}

    def details(self, key):
        matrix, _, key_cells = _make_matrix(key)
        return {"matrix": matrix, "key_cells": [[r, c] for r, c in sorted(key_cells)],
                "conventions": ["I and J share a cell; J is treated as I.",
                                "Insert X between repeated letters in a pair.",
                                "Add a filler if the letter count is odd."]}

    def _run(self, text, key, encrypting):
        matrix, positions, key_cells = _make_matrix(key)
        original, template = extract_letters(text)
        normalized = [to_char(n).replace("J", "I") for n in original]
        pairs = _prepare_pairs(normalized) if encrypting else [
            (normalized[i], normalized[i + 1] if i + 1 < len(normalized) else "X")
            for i in range(0, len(normalized), 2)
        ]
        steps = [Step(0, "Build the 5 x 5 matrix",
                      "Write the keyword without repeated letters, treat J as I, then fill the remaining cells alphabetically.",
                      input=key, output=" / ".join("".join(row) for row in matrix),
                      state={"matrix": [[ord(ch) - 65 for ch in row] for row in matrix],
                             "key_cells": [[r, c] for r, c in sorted(key_cells)]})]
        pair_text = " ".join(a + b for a, b in pairs)
        filler_note = "X is inserted between repeated letters and at the end when needed." if encrypting else "Ciphertext is read in pairs."
        steps.append(Step(1, "Prepare letter pairs", f"{filler_note} J is treated as I.",
                          input="".join(normalized), output=pair_text,
                          state={"pair_count": len(pairs), "pairs": pair_text}))
        output_letters = []
        for i, (a, b) in enumerate(pairs):
            ra, ca = positions[a]
            rb, cb = positions[b]
            if ra == rb:
                move = 1 if encrypting else -1
                oa, ob = matrix[ra][(ca + move) % 5], matrix[rb][(cb + move) % 5]
                rule = "same row: shift each letter one cell right" if encrypting else "same row: shift each letter one cell left"
            elif ca == cb:
                move = 1 if encrypting else -1
                oa, ob = matrix[(ra + move) % 5][ca], matrix[(rb + move) % 5][cb]
                rule = "same column: shift each letter one cell down" if encrypting else "same column: shift each letter one cell up"
            else:
                oa, ob = matrix[ra][cb], matrix[rb][ca]
                rule = "rectangle: swap columns to take the opposite corners"
            output_letters.extend((oa, ob))
            if i < TRACE_LIMIT // 2:  # TRACE_LIMIT counts letters; each pair is two
                direction = "Encrypt" if encrypting else "Decrypt"
                steps.append(Step(len(steps), f"{direction} pair {a}{b}",
                                  f"The letters are at row {ra + 1}, column {ca + 1} and row {rb + 1}, column {cb + 1}. Apply the {rule} rule to get {oa}{ob}.",
                                  input=a + b, output=oa + ob,
                                  formula=f"{rule}: {a}{b} -> {oa}{ob}",
                                  state={"first_row": ra, "first_column": ca,
                                         "second_row": rb, "second_column": cb,
                                         "matrix": [[ord(ch) - 65 for ch in row] for row in matrix]},
                                  quizzable=True))
        return CipherResult(rebuild(template, [ord(ch) - 65 for ch in output_letters]), steps)

    def encrypt(self, text, key):
        return self._run(text, key, True)

    def decrypt(self, text, key):
        return self._run(text, key, False)


module = Playfair()
