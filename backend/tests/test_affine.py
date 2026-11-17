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
