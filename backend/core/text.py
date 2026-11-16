"""Shared text handling: only A-Z / a-z are transformed, everything else stays put."""
import string

_LETTERS = set(string.ascii_letters)


def is_letter(ch: str) -> bool:
    return ch in _LETTERS


def extract_letters(text: str):
    """Return (letters, template). letters are 0..25 (A=0). template is passed to rebuild()."""
    letters = [ord(ch.upper()) - 65 for ch in text if ch in _LETTERS]
    return letters, text


def rebuild(template: str, out_letters) -> str:
    """Put out_letters back into the letter positions of template.
    Case of each original letter is kept; non-letters are untouched.
    Extra output letters (padding) are appended at the end in upper case."""
    out_letters = list(out_letters)
    result, i = [], 0
    for ch in template:
        if ch in _LETTERS and i < len(out_letters):
            c = chr(out_letters[i] % 26 + 65)
            result.append(c if ch.isupper() else c.lower())
            i += 1
        elif ch in _LETTERS:
            continue  # fewer output letters than input letters: drop the rest
        else:
            result.append(ch)
    result.extend(chr(n % 26 + 65) for n in out_letters[i:])
    return "".join(result)


def to_char(n: int) -> str:
    return chr(n % 26 + 65)
