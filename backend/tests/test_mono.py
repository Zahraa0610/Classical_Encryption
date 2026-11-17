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
    assert len(long.output) == 100 and len(long.steps) == 1 + 40


def test_api():
    client = create_app().test_client()
    key = client.get("/api/ciphers/mono/random-key").get_json()["key"]
    r = client.post("/api/ciphers/mono/encrypt", json={"text": "Attack at dawn", "key": key}).get_json()
    assert r["details"] == {"plain": "ABCDEFGHIJKLMNOPQRSTUVWXYZ", "cipher": key}
    back = client.post("/api/ciphers/mono/decrypt", json={"text": r["output"], "key": key}).get_json()
    assert back["output"] == "Attack at dawn"
    bad = client.post("/api/ciphers/mono/validate", json={"key": "ABC"})
    assert bad.status_code == 400 and "missing" in bad.get_json()["error"]
