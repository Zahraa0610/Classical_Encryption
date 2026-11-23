import pytest

from app import create_app
from ciphers.mono import module as mono
from core.types import InvalidKey

KEY = "QWERTYUIOPASDFGHJKLZXCVBNM"


def test_known_encryption():
    # A->Q, B->W, C->E ... H->I, E->T, L->S, O->G
    assert mono.encrypt("HELLO", KEY).output == "ITSSG"
    assert mono.decrypt("ITSSG", KEY).output == "HELLO"


def test_round_trip_random_key():
    for _ in range(20):
        key = mono.validate_key(mono.random_key())
        text = "The quick brown fox jumps over the lazy dog."
        assert mono.decrypt(mono.encrypt(text, key).output, key).output == text


def test_case_and_punctuation_kept():
    enc = mono.encrypt("Hello, World!", KEY).output
    assert enc[0].isupper() and enc[1:5].islower() and enc[5:7] == ", " and enc[-1] == "!"
    assert enc[7].isupper()
    assert mono.decrypt(enc, KEY).output == "Hello, World!"


def test_key_is_cleaned():
    assert mono.validate_key("qwer tyui opas dfgh jklz xcvb nm") == KEY


@pytest.mark.parametrize("raw, words", [
    ("ABC", ["3 letters", "missing: D"]),
    ("AACDEFGHIJKLMNOPQRSTUVWXYZ", ["repeated: A", "missing: B"]),
    ("ABCDEFGHIJKLMNOPQRSTUVWXY1", ["only contain letters", "1"]),
    (42, ["26 letters"]),
])
def test_invalid_keys_explain_problem(raw, words):
    with pytest.raises(InvalidKey) as e:
        mono.validate_key(raw)
    for w in words:
        assert w in str(e.value)


def test_steps():
    steps = mono.encrypt("Hi!", KEY).steps
    assert steps[0].title == "Build the mapping table"
    assert [s.output for s in steps[1:]] == ["I", "O"]
    assert all(s.quizzable for s in steps[1:])
    long = mono.encrypt("A" * 100, KEY)
    assert len(long.output) == 100 and len(long.steps) == 1 + 40 + 1
    assert long.steps[-1].title == "The remaining letters"


def test_api():
    client = create_app().test_client()
    key = client.get("/api/ciphers/mono/random-key").get_json()["key"]
    r = client.post("/api/ciphers/mono/encrypt", json={"text": "Attack at dawn", "key": key}).get_json()
    assert r["details"] == {"plain": "ABCDEFGHIJKLMNOPQRSTUVWXYZ", "cipher": key}
    back = client.post("/api/ciphers/mono/decrypt", json={"text": r["output"], "key": key}).get_json()
    assert back["output"] == "Attack at dawn"
    bad = client.post("/api/ciphers/mono/validate", json={"key": "ABC"})
    assert bad.status_code == 400 and "missing" in bad.get_json()["error"]


# ------------------------------------------------------- text edge cases ---
@pytest.mark.parametrize("fn", ["encrypt", "decrypt"])
def test_empty_text(fn):
    r = getattr(mono, fn)("", KEY)
    assert r.output == "" and r.steps[-1].title.startswith("No letters")


@pytest.mark.parametrize("text", ["123 456", "!?., ;:-", "  \n\t ", "2024-11-17 #42"])
def test_text_without_letters_is_unchanged(text):
    enc = mono.encrypt(text, KEY)
    assert enc.output == text and not any(s.quizzable for s in enc.steps)
    assert mono.decrypt(text, KEY).output == text


def test_multi_line_text_keeps_line_breaks():
    text = "Line one,\nLine TWO!\r\n\n  indented 3rd line."
    enc = mono.encrypt(text, KEY).output
    assert enc.count("\n") == text.count("\n") and "\r\n" in enc
    assert mono.decrypt(enc, KEY).output == text


def test_digits_punctuation_and_case_positions_kept():
    text = "AbC 1, d-E? 99 xYz!"
    enc = mono.encrypt(text, KEY).output
    assert len(enc) == len(text)
    for a, b in zip(text, enc):
        if a.isalpha():
            assert b.isalpha() and a.isupper() == b.isupper()
        else:
            assert a == b


def test_long_text_full_output_correct_past_trace_limit():
    text = ("The quick brown fox jumps over the lazy dog. " * 6).strip()
    enc = mono.encrypt(text, KEY)
    expected = "".join(KEY[ord(c.upper()) - 65] if c.isalpha() else c for c in text)
    assert enc.output.upper() == expected
    assert sum(1 for s in enc.steps if s.quizzable) == 40
    assert mono.decrypt(enc.output, KEY).output == text


# --------------------------------------------------------------- key rule ---
@pytest.mark.parametrize("raw", [
    "qwertyuiopasdfghjklzxcvbnm",
    "QWERTYUIOPASDFGHJKLZXCVBNM",
    "  QWE RTY UIO PAS DFG HJK LZX CVB NM  ",
    "QWERTYUIOPASDFGHJKLZXCVBNM\n",
    "qWeRtYuIoPaSdFgHjKlZxCvBnM",
    {"alphabet": "qwertyuiopasdfghjklzxcvbnm"},
])
def test_key_rule_accepts(raw):
    assert mono.validate_key(raw) == KEY


@pytest.mark.parametrize("raw, words", [
    ("", ["empty"]),
    ("    ", ["empty"]),
    ("QWERTYUIOPASDFGHJKLZXCVBN", ["too short", "25 letters", "missing: M"]),
    ("QWERTYUIOPASDFGHJKLZXCVBNMA", ["too long", "27 letters", "repeated: A"]),
    ("QWERTYUIOPASDFGHJKLZXCVBNQ", ["26 letters, but not all different", "repeated: Q", "missing: M"]),
    ("QWERTYUIOPASDFGHJKLZXCVB-M", ["only contain letters", "-"]),
    ("QWERTYUIOPASDFGHJKLZXCVB1M", ["only contain letters", "1"]),
    ("QWERTYUIOPASDFGHJKLZXCVBÉM", ["only contain letters", "É"]),
    ("QWERTY,UIOP.ASDF", ["Remove: , ."]),
    (None, ["26 letters"]),
    (["Q", "W"], ["26 letters"]),
    ({"alphabet": None}, ["26 letters"]),
])
def test_key_rule_rejects(raw, words):
    with pytest.raises(InvalidKey) as e:
        mono.validate_key(raw)
    for w in words:
        assert w in str(e.value), str(e.value)


def test_api_bad_keys_are_400_with_message():
    client = create_app().test_client()
    for key in ("", "abc", "QWERTYUIOPASDFGHJKLZXCVBNQ", None, 7):
        r = client.post("/api/ciphers/mono/encrypt", json={"text": "hi", "key": key})
        assert r.status_code == 400 and r.get_json()["ok"] is False and r.get_json()["error"]


def test_api_lower_case_key_with_spaces():
    client = create_app().test_client()
    r = client.post("/api/ciphers/mono/encrypt",
                    json={"text": "Hello, World!", "key": "qwer tyui opas dfgh jklz xcvb nm"}).get_json()
    assert r["ok"] and r["output"] == mono.encrypt("Hello, World!", KEY).output
