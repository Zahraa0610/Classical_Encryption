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
    assert len(affine.encrypt("A" * 100, KEY).steps) == 1 + 40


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
