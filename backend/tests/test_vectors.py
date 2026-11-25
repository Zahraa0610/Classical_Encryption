"""Student 4 acceptance and contract checks for the discovered cipher modules.

Run from backend: python -m pytest tests/test_vectors.py -q -rs
Missing planned ciphers skip known-answer cases. Present ciphers must pass;
import errors and broken contracts deliberately remain failures.
"""
import json
import string

import pytest

from app import create_app
from core.registry import load_ciphers
from core.types import TRACE_LIMIT, CipherModule, CipherResult, InvalidKey


CIPHERS = load_ciphers()
OWNERS = {"caesar": "Student 1 (starter)", "affine": "Student 2", "mono": "Student 2",
          "vigenere": "Student 3", "playfair": "Student 3", "hill": "Student 4"}
KEY2 = [[3, 3], [2, 5]]
KEY3 = [[6, 24, 1], [13, 16, 10], [20, 17, 15]]
DEFAULT_KEYS = {"caesar": {"shift": 3}, "affine": {"a": 5, "b": 8},
                "mono": "QWERTYUIOPASDFGHJKLZXCVBNM", "vigenere": "LEMON",
                "playfair": "playfair example", "hill": KEY2}
INVALID_KEYS = {
    "caesar": [None, {"shift": -1}, {"shift": 26}, {"shift": "bad"}],
    "affine": [None, {"a": 2, "b": 8}, {"a": 13, "b": 8}],
    "mono": [None, "", "A" * 26, "ABCDEFGHIJKLMNOPQRSTUVWXY1"],
    "vigenere": ["", "123 !"],
    "playfair": [None, {}, 17],
    "hill": [None, [[1]], [[2, 4], [2, 4]], [[13, 0], [0, 1]]]}

# Independent known answers; never generate the expected ciphertext with the cipher.
# The optional prepared plaintext records a cipher's documented lossy convention.
VECTORS = [
    pytest.param("caesar", {"shift": 3}, "Hello, World!", "Khoor, Zruog!", None, id="caesar"),
    pytest.param("affine", {"a": 5, "b": 8}, "AFFINE CIPHER", "IHHWVC SWFRCP", None, id="affine"),
    pytest.param("mono", "QWERTYUIOPASDFGHJKLZXCVBNM", "ABC XYZ", "QWE BNM", None, id="mono"),
    pytest.param("vigenere", "LEMON", "ATTACKATDAWN", "LXFOPVEFRNHR", None, id="vigenere"),
    pytest.param("playfair", "playfair example", "Hide the gold in the tree stump",
                 "BMODZBXDNABEKUDMUIXMMOUVIF", "HIDETHEGOLDINTHETREXESTUMP", id="playfair"),
    pytest.param("hill", KEY2, "HELP", "HIAT", None, id="hill-2x2"),
    pytest.param("hill", KEY3, "ACT", "POH", None, id="hill-3x3"),
]


def _letters(text):
    return "".join(char.upper() for char in text if char in string.ascii_letters)


def _cipher_or_skip(cipher_id):
    if cipher_id not in CIPHERS:
        pytest.skip(f"{cipher_id} has not been added to this checkout ({OWNERS[cipher_id]}).")
    return CIPHERS[cipher_id]


def _default_key(cipher):
    raw = DEFAULT_KEYS[cipher.id] if cipher.id in DEFAULT_KEYS else cipher.random_key()
    return cipher.validate_key(raw)


def _expected_text(template, prepared_letters):
    """Independent formatting expectation: preserve slots, append padding uppercase."""
    result = []
    position = 0
    for char in template:
        if char in string.ascii_letters:
            letter = prepared_letters[position]
            result.append(letter.lower() if char.islower() else letter)
            position += 1
        else:
            result.append(char)
    return "".join(result) + prepared_letters[position:]


def _expected_roundtrip(cipher_id, text, key, playfair_letters):
    prepared = _letters(text)
    if cipher_id == "playfair":
        prepared = playfair_letters
    elif cipher_id == "hill":
        prepared += "X" * ((-len(prepared)) % len(key))
    return _expected_text(text, prepared)


def _assert_formatting(template, output):
    assert len(output) >= len(template)
    for position, char in enumerate(template):
        if char in string.ascii_letters:
            assert output[position] in string.ascii_letters
            assert output[position].isupper() == char.isupper()
        else:
            assert output[position] == char, f"Non-letter changed at position {position}"
    assert all(char in string.ascii_uppercase for char in output[len(template):])


def _valid_state_value(value):
    if type(value) in (str, int):
        return True
    return isinstance(value, list) and (
        all(type(item) is int for item in value)
        or all(isinstance(row, list) and all(type(item) is int for item in row) for row in value))


def _assert_steps(steps):
    assert isinstance(steps, list) and steps, "Educational steps must not be empty"
    for index, step in enumerate(steps):
        assert step["index"] == index
        assert isinstance(step["title"], str) and step["title"].strip()
        assert isinstance(step["explanation"], str) and step["explanation"].strip()
        assert isinstance(step["input"], str) and isinstance(step["output"], str)
        assert step["formula"] is None or isinstance(step["formula"], str)
        assert type(step["quizzable"]) is bool
        state = step["state"]
        assert state is None or (isinstance(state, dict) and all(
            isinstance(name, str) and _valid_state_value(value) for name, value in state.items()))
    json.dumps(steps, allow_nan=False)


@pytest.fixture(scope="module")
def client():
    app = create_app()
    app.config["TESTING"] = True
    return app.test_client()


@pytest.fixture(params=sorted(CIPHERS), ids=sorted(CIPHERS))
def cipher(request):
    return CIPHERS[request.param]


def test_registry_is_not_empty():
    assert CIPHERS, "No ciphers discovered; the QA suite must not pass without exercising a cipher"


@pytest.mark.parametrize("cipher_id,raw,plain,expected,prepared", VECTORS)
def test_known_answer_encrypt(cipher_id, raw, plain, expected, prepared):
    module = _cipher_or_skip(cipher_id)
    result = module.encrypt(plain, module.validate_key(raw))
    actual = _letters(result.output) if prepared is not None else result.output
    assert actual == expected, f"{cipher_id} encryption mismatch; owner: {OWNERS[cipher_id]}"


@pytest.mark.parametrize("cipher_id,raw,plain,expected,prepared", VECTORS)
def test_known_answer_decrypt(cipher_id, raw, plain, expected, prepared):
    module = _cipher_or_skip(cipher_id)
    result = module.decrypt(expected, module.validate_key(raw))
    actual = _letters(result.output) if prepared is not None else result.output
    assert actual == (prepared if prepared is not None else plain), f"{cipher_id} decryption mismatch; owner: {OWNERS[cipher_id]}"


@pytest.mark.parametrize("text,playfair_letters", [
    pytest.param("", "", id="empty"),
    pytest.param("123 !\n é🙂", "", id="nonletters"),
    pytest.param("Hi, Bob!\nOK 42", "HIBOBOKX", id="mixed-case-and-newline"),
    pytest.param("Hello, World!", "HELXLOWORLDX", id="repeated-letters"),
    pytest.param("Jig!", "IXIG", id="playfair-j-convention"),
    pytest.param("a", "AX", id="padding"),
    pytest.param("AX", "AX", id="retain-trailing-x"),
])
def test_roundtrip_and_formatting(cipher, text, playfair_letters):
    key = _default_key(cipher)
    encrypted = cipher.encrypt(text, key)
    decrypted = cipher.decrypt(encrypted.output, key)
    _assert_formatting(text, encrypted.output)
    _assert_formatting(encrypted.output, decrypted.output)
    assert decrypted.output == _expected_roundtrip(cipher.id, text, key, playfair_letters)


def test_module_and_step_contract(cipher):
    assert isinstance(cipher, CipherModule)
    assert CIPHERS[cipher.id] is cipher
    assert cipher.name.strip() and cipher.summary.strip()
    key = _default_key(cipher)
    assert isinstance(cipher.details(key), dict)
    json.dumps(cipher.details(key), allow_nan=False)
    for result in (cipher.encrypt("ABCDEF", key), cipher.decrypt("ABCDEF", key), cipher.encrypt("", key)):
        assert isinstance(result, CipherResult) and isinstance(result.output, str)
        data = result.to_json()
        assert data["output"] == result.output
        _assert_steps(data["steps"])
        if result.output:
            assert any(step["quizzable"] for step in data["steps"]), "Practice and Speed Test need quizzable steps"


@pytest.mark.parametrize("sample", range(5), ids=lambda n: f"random-key-{n + 1}")
def test_random_key_roundtrip(cipher, sample):
    raw = cipher.random_key()
    json.dumps(raw, allow_nan=False)
    key = cipher.validate_key(raw)
    # Even length and no repeated-letter digraphs: valid without Playfair fillers
    # or Hill padding, for either matrix size. This must be an exact round trip.
    text = "AbCdEf, GhIkLm! 42"
    encrypted = cipher.encrypt(text, key)
    assert cipher.decrypt(encrypted.output, key).output == text


def test_invalid_keys_have_explanations(cipher):
    for raw in INVALID_KEYS.get(cipher.id, [None]):
        with pytest.raises(InvalidKey) as caught:
            cipher.validate_key(raw)
        assert str(caught.value).strip(), f"{cipher.id} rejected {raw!r} without an explanation"


def test_full_output_with_bounded_trace(cipher):
    key = _default_key(cipher)
    short = cipher.encrypt("AB" * (TRACE_LIMIT // 2), key)
    text = "AB" * (TRACE_LIMIT * 2 + 1)
    long = cipher.encrypt(text, key)
    expected = _expected_roundtrip(cipher.id, text, key, text)
    assert len(long.output) == len(expected), "Trace limit must not truncate ciphertext"
    assert cipher.decrypt(long.output, key).output == expected
    # Accommodate a final summary/trace notice, while detecting per-block steps
    # that keep growing after the first TRACE_LIMIT letters.
    assert len(long.steps) <= len(short.steps) + 2, "Educational trace grows beyond TRACE_LIMIT"


@pytest.mark.parametrize("cipher_id,raw,plain,expected,prepared", VECTORS)
def test_known_answers_through_api(client, cipher_id, raw, plain, expected, prepared):
    _cipher_or_skip(cipher_id)
    for direction, text, answer in [("encrypt", plain, expected), ("decrypt", expected, prepared or plain)]:
        response = client.post(f"/api/ciphers/{cipher_id}/{direction}", json={"text": text, "key": raw})
        assert response.status_code == 200
        data = response.get_json()
        assert data["ok"] is True and isinstance(data["details"], dict)
        assert (_letters(data["output"]) if prepared is not None else data["output"]) == answer
        _assert_steps(data["steps"])


def test_discovery_random_and_validation_api(client, cipher):
    entries = client.get("/api/ciphers").get_json()
    entry = next(item for item in entries if item["id"] == cipher.id)
    assert entry == {"id": cipher.id, "name": cipher.name, "summary": cipher.summary}
    response = client.get(f"/api/ciphers/{cipher.id}/random-key")
    assert response.status_code == 200
    raw = response.get_json()["key"]
    key = cipher.validate_key(raw)
    response = client.post(f"/api/ciphers/{cipher.id}/validate", json={"key": raw})
    assert response.status_code == 200
    assert response.get_json() == {"ok": True, "details": cipher.details(key)}


@pytest.mark.parametrize("endpoint", ["validate", "encrypt", "decrypt"])
def test_invalid_key_api(client, cipher, endpoint):
    for raw in INVALID_KEYS.get(cipher.id, [None]):
        response = client.post(f"/api/ciphers/{cipher.id}/{endpoint}", json={"text": "ABCDEF", "key": raw})
        assert response.status_code == 400
        data = response.get_json()
        assert data["ok"] is False and isinstance(data["error"], str) and data["error"].strip()
