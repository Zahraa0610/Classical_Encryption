"""Vigenere cipher with a letter-by-letter teaching trace."""
import random
import string

from core.text import extract_letters, rebuild, to_char
from core.types import TRACE_LIMIT, CipherModule, CipherResult, InvalidKey, Step

ALPHABET = string.ascii_uppercase


class Vigenere(CipherModule):
    id = "vigenere"
    name = "Vigenere"
    summary = "Use a repeating keyword to shift each message letter by a different amount."

    def validate_key(self, raw):
        if isinstance(raw, dict):
            raw = raw.get("key", raw.get("keyword", ""))
        if not isinstance(raw, str):
            raise InvalidKey("Enter a word or sentence containing at least one letter A-Z.")
        key = "".join(ch for ch in raw.upper() if ch in ALPHABET)
        if not key:
            raise InvalidKey("The key must contain at least one letter A-Z.")
        return key

    def random_key(self):
        return {"key": "LEMON"}

    def details(self, key):
        return {"key": key}

    def _run(self, text, key, encrypting):
        letters, template = extract_letters(text)
        key_numbers = [ord(ch) - 65 for ch in key]
        aligned = []
        k = 0
        for ch in text:
            if ch.upper() in ALPHABET and len(ch) == 1:
                aligned.append(key[k % len(key)])
                k += 1
            else:
                aligned.append(" " if ch != "\n" else "\n")
        stream = "".join(aligned)
        direction = "Encrypt" if encrypting else "Decrypt"
        steps = [
            Step(0, "Clean the key", "Only letters are used as the repeating keyword.",
                 input=str(key), output=key, state={"clean_key": key}),
            Step(1, "Align the key stream", "The key advances once for each message letter. Spaces and punctuation do not consume key letters.",
                 input=text, output=stream, state={"message": text, "key_stream": stream}),
        ]
        output_numbers = []
        key_position = 0
        for index, value in enumerate(letters):
            key_value = key_numbers[key_position % len(key_numbers)]
            result = (value + key_value if encrypting else value - key_value) % 26
            output_numbers.append(result)
            if index < TRACE_LIMIT:
                src, key_char, dst = to_char(value), to_char(key_value), to_char(result)
                formula = (f"C = ({value} + {key_value}) mod 26 = {result} -> {dst}" if encrypting
                           else f"P = ({value} - {key_value}) mod 26 = {result} -> {dst}")
                explanation = (f"{src} is {value} and key letter {key_char} is {key_value}. Add them and reduce modulo 26 to get {dst}." if encrypting
                              else f"{src} is {value} and key letter {key_char} is {key_value}. Subtract the key value and reduce modulo 26 to get {dst}.")
                steps.append(Step(len(steps), f"{direction} letter {src}", explanation,
                                  input=src, output=dst, formula=formula,
                                  state={"message_number": value, "key_letter": key_char,
                                         "key_number": key_value, "result_number": result},
                                  quizzable=True))
            key_position += 1
        return CipherResult(rebuild(template, output_numbers), steps)

    def encrypt(self, text, key):
        return self._run(text, key, True)

    def decrypt(self, text, key):
        return self._run(text, key, False)


module = Vigenere()
