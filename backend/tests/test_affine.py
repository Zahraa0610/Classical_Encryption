import pytest

from app import create_app
from ciphers.affine import VALID_A
from ciphers.affine import module as affine
from core.types import InvalidKey

KEY = affine.validate_key({"a": 5, "b": 8})


def test_acceptance_vector():
    assert affine.encrypt("AFFINE CIPHER", KEY).output == "IHHWVC SWFRCP"
    assert affine.decrypt("IHHWVC SWFRCP", KEY).output == "AFFINE CIPHER"


def test_case_and_punctuation_kept():
    enc = affine.encrypt("Hello, World!", KEY).output
    assert enc == "Rclla, Oaplx!"
    assert affine.decrypt(enc, KEY).output == "Hello, World!"


def test_round_trip_every_valid_key():
    text = "The quick brown fox jumps over the lazy dog."
    for a in VALID_A:
        for b in (0, 7, 25):
            key = affine.validate_key({"a": a, "b": b})
            assert affine.decrypt(affine.encrypt(text, key).output, key).output == text


def test_valid_a_list():
    assert VALID_A == [1, 3, 5, 7, 9, 11, 15, 17, 19, 21, 23, 25]


def test_numeric_strings_accepted():
    assert affine.validate_key({"a": "5", "b": "8"}) == (5, 8)


@pytest.mark.parametrize("raw, words", [
    ({"a": 13, "b": 1}, ["a = 13", "1, 3, 5, 7, 9, 11, 15, 17, 19, 21, 23, 25"]),
    ({"a": 4, "b": 1}, ["factor 2"]),
    ({"a": 5, "b": 30}, ["between 0 and 25"]),
    ({"a": "x", "b": 1}, ["whole number"]),
    ({"a": 5}, ["two numbers"]),
    ("5,8", ["two numbers"]),
])
def test_invalid_keys_explain_problem(raw, words):
    with pytest.raises(InvalidKey) as e:
        affine.validate_key(raw)
    for w in words:
        assert w in str(e.value)


def test_encrypt_steps():
    steps = affine.encrypt("Hi", KEY).steps
    assert steps[0].title == "Check the key"
    h = steps[1]  # H = 7: 5*7+8 = 43, 43 mod 26 = 17 -> R
    assert h.output == "R" and h.quizzable
    assert h.formula == "C = (5 x 7 + 8) mod 26 = 43 mod 26 = 17 -> R"
    long = affine.encrypt("A" * 100, KEY)
    assert len(long.steps) == 1 + 40 + 1 and long.steps[-1].title == "The remaining letters"


def test_decrypt_finds_inverse_first():
    steps = affine.decrypt("R", KEY).steps
    assert steps[1].title == "Find the inverse of a" and steps[1].output == "21"
    assert steps[2].output == "H"


def test_api():
    client = create_app().test_client()
    key = client.get("/api/ciphers/affine/random-key").get_json()["key"]
    r = client.post("/api/ciphers/affine/encrypt", json={"text": "Attack at dawn", "key": key}).get_json()
    back = client.post("/api/ciphers/affine/decrypt", json={"text": r["output"], "key": key}).get_json()
    assert back["output"] == "Attack at dawn"
    d = client.post("/api/ciphers/affine/validate", json={"key": {"a": 5, "b": 8}}).get_json()["details"]
    assert d["a_inverse"] == 21 and d["cipher"].startswith("INSXC")
    bad = client.post("/api/ciphers/affine/validate", json={"key": {"a": 2, "b": 0}})
    assert bad.status_code == 400 and "Choose a from" in bad.get_json()["error"]


# ------------------------------------------------------------------ crack ---
from ciphers.affine import crack  # noqa: E402

PARAGRAPH = (
    "Every student in the network security course meets the affine cipher early in the term. "
    "The cipher takes each letter, turns it into a number, multiplies it by a secret value, adds "
    "another secret value, and then reduces the result modulo twenty six. It seems secure at first, "
    "yet the attacker only needs the letter frequencies of the ciphertext to recover the key. In "
    "English text the letter E appears more often than any other letter, and the letter T is usually "
    "the next most common. By matching these two letters with the two most frequent ciphertext "
    "letters, the student writes two equations and solves them to get the secret key."
)


def test_crack_finds_key_with_e_and_t():
    cipher = affine.encrypt(PARAGRAPH, KEY).output
    r = crack(cipher, "E", "T")
    assert r["observed"] == ["C", "Z"]  # E -> C, T -> Z under a=5, b=8
    assert {"a": 5, "b": 8} in [{"a": c["a"], "b": c["b"]} for c in r["candidates"]]
    good = next(c for c in r["candidates"] if (c["a"], c["b"]) == (5, 8))
    assert good["preview"].startswith("Every student") and good["aInverse"] == 21
    assert r["frequencies"][0]["letter"] == "C" and r["frequencies"][1]["letter"] == "Z"
    assert len(r["equations"]) == 3 and r["keysTried"] == 312


def test_crack_any_two_letters():
    # assume the wrong order: T first, E second -> still a valid search, other keys
    cipher = affine.encrypt(PARAGRAPH, KEY).output
    r = crack(cipher, "t", "e")
    assert r["assumed"] == ["T", "E"]
    assert (5, 8) not in [(c["a"], c["b"]) for c in r["candidates"]]


def test_crack_no_candidate_suggests_swap():
    # E=4, O=14 and top letters A=0, B=1 give a x 16 = 25 (mod 26):
    # the left side is always even and 25 is odd, so no key fits.
    r = crack("AAAABBB", "E", "O")
    assert r["candidates"] == [] and "swapping" in r["message"]


@pytest.mark.parametrize("text, first, second", [
    ("AAAA", "E", "T"),
    ("ABAB", "E", "E"),
    ("ABAB", "EE", "T"),
    ("ABAB", "1", "T"),
])
def test_crack_bad_input(text, first, second):
    with pytest.raises(InvalidKey):
        crack(text, first, second)


def test_crack_api():
    client = create_app().test_client()
    cipher = affine.encrypt(PARAGRAPH, KEY).output
    r = client.post("/api/ciphers/affine/crack", json={"text": cipher, "first": "E", "second": "T"})
    assert r.status_code == 200 and any(c["a"] == 5 and c["b"] == 8 for c in r.get_json()["candidates"])
    bad = client.post("/api/ciphers/affine/crack", json={"text": "", "first": "E", "second": "T"})
    assert bad.status_code == 400 and bad.get_json()["ok"] is False


# ------------------------------------------------------- text edge cases ---
@pytest.mark.parametrize("fn", ["encrypt", "decrypt"])
def test_empty_text(fn):
    r = getattr(affine, fn)("", KEY)
    assert r.output == ""
    assert r.steps[-1].title.startswith("No letters")


@pytest.mark.parametrize("text", ["123 456", "!?., ;:-", "   \n\t ", "2024-11-17 #42"])
def test_text_without_letters_is_unchanged(text):
    enc = affine.encrypt(text, KEY)
    assert enc.output == text and "no letters" in enc.steps[-1].explanation
    assert affine.decrypt(text, KEY).output == text
    assert not any(s.quizzable for s in enc.steps)


def test_multi_line_text_keeps_line_breaks():
    text = "Line one,\nLine TWO!\r\n\n  indented 3rd line."
    enc = affine.encrypt(text, KEY).output
    assert enc.count("\n") == text.count("\n") and "\r\n" in enc
    assert affine.decrypt(enc, KEY).output == text


def test_digits_punctuation_and_case_positions_kept():
    text = "AbC 1, d-E? 99 xYz!"
    enc = affine.encrypt(text, KEY).output
    assert len(enc) == len(text)
    for a, b in zip(text, enc):
        if a.isalpha():
            assert b.isalpha() and a.isupper() == b.isupper()
        else:
            assert a == b


def test_long_text_full_output_correct_past_trace_limit():
    text = ("The quick brown fox jumps over the lazy dog. " * 6).strip()
    letters = sum(ch.isalpha() for ch in text)
    assert letters > 40
    enc = affine.encrypt(text, KEY)
    # every letter is encrypted, not only the 40 traced ones
    expected = "".join(
        chr((5 * (ord(c.upper()) - 65) + 8) % 26 + 65) if c.isalpha() else c for c in text)
    assert enc.output.upper() == expected
    assert sum(1 for s in enc.steps if s.quizzable) == 40
    assert str(letters - 40) in enc.steps[-1].explanation
    dec = affine.decrypt(enc.output, KEY)
    assert dec.output == text and sum(1 for s in dec.steps if s.quizzable) == 1 + 40


def test_negative_mod_is_explained():
    # R = 17 with b = 25: 17 - 25 = -8, -8 x 21 = -168, add 26 seven times -> 14 = O
    step = affine.decrypt("R", (5, 25)).steps[2]
    assert "negative" in step.explanation and "add 26 7 times" in step.explanation
    assert step.output == "O"


# --------------------------------------------------------------- key rule ---
@pytest.mark.parametrize("raw, words", [
    ({"a": 2, "b": 3}, ["factor 2", "Choose a from"]),
    ({"a": 13, "b": 3}, ["factor 13"]),
    ({"a": 0, "b": 3}, ["a = 0", "same"]),
    ({"a": 26, "b": 3}, ["between 0 and 25", "like a = 0"]),
    ({"a": 27, "b": 3}, ["between 0 and 25", "like a = 1", "type 1"]),
    ({"a": -1, "b": 3}, ["between 0 and 25", "like a = 25"]),
    ({"a": 5, "b": -3}, ["between 0 and 25", "like b = 23"]),
    ({"a": 5, "b": 26}, ["between 0 and 25"]),
    ({"a": 2.5, "b": 3}, ["whole number", "2.5"]),
    ({"a": "2.5", "b": 3}, ["whole number"]),
    ({"a": 5, "b": "abc"}, ["whole number", "abc"]),
    ({"a": True, "b": 3}, ["whole number"]),
    ({"a": [5], "b": 3}, ["whole number"]),
    ({"a": float("inf"), "b": 3}, ["whole number"]),
    ({"a": None, "b": 3}, ["a is missing"]),
    ({"a": "", "b": 3}, ["a is missing"]),
    ({"a": "  ", "b": 3}, ["a is missing"]),
    ({"b": 3}, ["a is missing"]),
    ({"a": 5, "b": ""}, ["b is missing"]),
    ({}, ["a is missing"]),
    (None, ["two numbers"]),
    ([5, 8], ["two numbers"]),
])
def test_key_rule(raw, words):
    with pytest.raises(InvalidKey) as e:
        affine.validate_key(raw)
    for w in words:
        assert w in str(e.value), str(e.value)


@pytest.mark.parametrize("raw, expected", [
    ({"a": "7", "b": "0"}, (7, 0)),
    ({"a": " 25 ", "b": "25"}, (25, 25)),
    ({"a": 5.0, "b": 8}, (5, 8)),
    ({"a": 1, "b": 0}, (1, 0)),
])
def test_key_rule_accepts(raw, expected):
    assert affine.validate_key(raw) == expected


def test_api_bad_keys_are_400_with_message():
    client = create_app().test_client()
    for key in ({"a": 4, "b": 1}, {"a": "", "b": 1}, {"a": 30, "b": 1}, None, "x"):
        r = client.post("/api/ciphers/affine/encrypt", json={"text": "hi", "key": key})
        assert r.status_code == 400 and r.get_json()["ok"] is False and r.get_json()["error"]


def test_api_empty_and_no_letter_text():
    client = create_app().test_client()
    for text in ("", "123 ?!", "\n\n"):
        r = client.post("/api/ciphers/affine/encrypt", json={"text": text, "key": {"a": 5, "b": 8}})
        body = r.get_json()
        assert r.status_code == 200 and body["output"] == text and body["steps"]


# ------------------------------------------------------- crack edge cases ---
def test_crack_works_with_other_letters():
    # a text where A and N are the two most common plaintext letters
    plain = "BANANA NAAN ANNA " * 4
    cipher = affine.encrypt(plain, KEY).output
    r = crack(cipher, "A", "N")
    assert r["assumed"] == ["A", "N"]
    good = next(c for c in r["candidates"] if (c["a"], c["b"]) == (5, 8))
    assert good["preview"] == plain


def test_crack_lower_case_and_spaces_in_letters():
    cipher = affine.encrypt(PARAGRAPH, KEY).output
    r = crack(cipher, " e ", "t")
    assert r["assumed"] == ["E", "T"] and any((c["a"], c["b"]) == (5, 8) for c in r["candidates"])


def test_crack_solving_explanation_unique_solution():
    cipher = affine.encrypt(PARAGRAPH, KEY).output
    r = crack(cipher, "E", "T")
    # E=4, T=19: d = 11 has an inverse, so a and b come out directly
    assert r["solving"][0].endswith("= 5.") and r["solving"][1].endswith("= 8.")
    assert r["warnings"] == []


def test_crack_very_short_text_warns():
    r = crack("KXKXQ", "E", "T")
    assert r["ok"] and any("Only 5 letters" in w for w in r["warnings"])


def test_crack_tie_for_first_place_warns():
    r = crack("QRQRZ", "E", "T")
    assert r["observed"] == ["Q", "R"]
    assert any("tied for most frequent" in w and "Swap" in w for w in r["warnings"])


def test_crack_tie_for_second_place_warns():
    r = crack("QQQRRZZ", "E", "T")
    assert r["observed"] == ["Q", "R"]
    assert any("Second place is a tie between R, Z" in w for w in r["warnings"])


def test_crack_no_candidate_explains_why():
    r = crack("AAAABBB", "E", "O")
    assert r["candidates"] == []
    assert any("not a multiple of 2" in line for line in r["solving"])
    assert "None of the 312" in r["message"]


def test_crack_unique_but_invalid_a():
    # E=4, F=5: d = 25 (inverse 25). Top letters A=0, N=13: e = 13 -> a = 13 x 25 mod 26 = 13
    r = crack("AAAANNN", "E", "F")
    assert r["candidates"] == []
    assert any("a = 13 shares a factor" in line for line in r["solving"])


@pytest.mark.parametrize("text, first, second, words", [
    ("", "E", "T", ["Paste a ciphertext"]),
    ("   \n ", "E", "T", ["Paste a ciphertext"]),
    ("123 456 !!", "E", "T", ["no letters"]),
    ("AAAA", "E", "T", ["only uses one letter (A)"]),
    ("a a A, a!", "E", "T", ["only uses one letter (A)"]),
    ("ABAB", "E", "E", ["E for both"]),
    ("ABAB", "e", "E", ["E for both"]),
    ("ABAB", "", "T", ["Enter the first"]),
    ("ABAB", "E", None, ["Enter the second"]),
    ("ABAB", "EE", "T", ["single letter"]),
    ("ABAB", "1", "T", ["single letter"]),
    ("ABAB", "É", "T", ["single letter"]),
    ("ABAB", 5, "T", ["single letter"]),
])
def test_crack_bad_input_messages(text, first, second, words):
    with pytest.raises(InvalidKey) as e:
        crack(text, first, second)
    for w in words:
        assert w in str(e.value), str(e.value)


def test_crack_api_bad_bodies():
    client = create_app().test_client()
    for body in ({"text": None}, {}, {"text": 123}, {"text": "ABAB", "first": "T", "second": "T"}):
        r = client.post("/api/ciphers/affine/crack", json=body)
        assert r.status_code == 400 and r.get_json()["ok"] is False and r.get_json()["error"], body
    r = client.post("/api/ciphers/affine/crack", json=[1, 2])
    assert r.status_code == 400 and "Send JSON" in r.get_json()["error"]
    r = client.post("/api/ciphers/affine/crack", data="not json", content_type="text/plain")
    assert r.status_code == 400


def test_crack_api_defaults_to_e_and_t():
    client = create_app().test_client()
    cipher = affine.encrypt(PARAGRAPH, KEY).output
    r = client.post("/api/ciphers/affine/crack", json={"text": cipher}).get_json()
    assert r["assumed"] == ["E", "T"] and "warnings" in r and "solving" in r
