import random

import pytest

from app import create_app
from ciphers.hill import determinant, inverse_matrix, module
from core.text import extract_letters
from core.types import TRACE_LIMIT, InvalidKey


KEY2 = [[3, 3], [2, 5]]
KEY3 = [[6, 24, 1], [13, 16, 10], [20, 17, 15]]


@pytest.mark.parametrize("key,plain,cipher,inverse", [
    (KEY2, "HELP", "HIAT", [[15, 17], [20, 9]]),
    (KEY3, "ACT", "POH", [[8, 5, 10], [21, 8, 21], [21, 12, 8]]),
])
def test_required_vectors(key, plain, cipher, inverse):
    validated = module.validate_key(key)
    assert module.encrypt(plain, validated).output == cipher
    assert module.decrypt(cipher, validated).output == plain
    assert module.details(validated)["inverse"] == inverse


@pytest.mark.parametrize("raw", [None, {}, "GYBNQKURP", [], [[1]],
    [[1, 0], [0]], [[1, 0, 0], [0, 1, 0]], [[1, 0], [0, 1], [0, 0]],
    [[True, 0], [0, 1]], [[1.0, 0], [0, 1]], [["1", 0], [0, 1]],
    [[None, 0], [0, 1]], [[2, 4], [2, 4]], [[2, 0], [0, 1]], [[13, 0], [0, 1]]])
def test_reject_invalid_keys(raw):
    with pytest.raises(InvalidKey, match=".+"):
        module.validate_key(raw)


def test_singular_key_explanation():
    with pytest.raises(InvalidKey, match=r"det\(K\) = 0.*gcd\(0, 26\) = 26.*no inverse"):
        module.validate_key([[2, 4], [2, 4]])


def test_key_entries_normalized_without_mutation():
    raw = [[29, -23], [28, 31]]
    assert module.validate_key(raw) == KEY2
    assert raw == [[29, -23], [28, 31]]


@pytest.mark.parametrize("key", [KEY2, KEY3, [[0, 1], [1, 0]],
    [[0, 1, 0], [1, 0, 0], [0, 0, 1]], [[2, 1], [13, 1]]])
def test_inverse_identity_including_nonunit_pivots(key):
    inverse = inverse_matrix(module.validate_key(key))
    size = len(key)
    for left, right in [(key, inverse), (inverse, key)]:
        assert [[sum(left[i][k] * right[k][j] for k in range(size)) % 26
                 for j in range(size)] for i in range(size)] == [
                     [int(i == j) for j in range(size)] for i in range(size)]


@pytest.mark.parametrize("key", [KEY2, KEY3])
@pytest.mark.parametrize("text", ["", "42 !\n é🙂", "Hi, Bob!\nOK 42", "Hello, World!", "X", "EndsWithXX", "a" * 101])
def test_text_and_padding(key, text):
    result = module.encrypt(text, key)
    letters, _ = extract_letters(text)
    padding = (-len(letters)) % len(key)
    assert module.decrypt(result.output, key).output == text + "X" * padding
    assert result.steps
    for i, char in enumerate(text):
        if char.isascii() and char.isalpha():
            assert result.output[i].isupper() == char.isupper()
        else:
            assert result.output[i] == char


def test_step_math_and_contract():
    result = module.encrypt("HELP", KEY2)
    assert [s.index for s in result.steps] == list(range(len(result.steps)))
    assert result.steps[0].state["determinant"] == 9
    assert result.steps[3].state["cofactors"] == [[5, -2], [-3, 3]]
    assert result.steps[4].state["adjugate"] == [[5, -3], [-2, 3]]
    products = [s for s in result.steps if "matrix × vector" in s.title]
    assert products[0].state["product"] == [33, 34]
    assert [s.output for s in result.steps if s.quizzable] == ["HI", "AT"]
    decryption = module.decrypt("HIAT", KEY2)
    assert next(s for s in decryption.steps if "matrix × vector" in s.title).state["matrix"] == inverse_matrix(KEY2)
    for step in result.to_json()["steps"]:
        assert all(field in step for field in ["index", "title", "explanation", "input", "output"])


@pytest.mark.parametrize("key", [KEY2, KEY3])
def test_trace_bounded_but_output_complete(key):
    result = module.encrypt("A" * 1000, key)
    assert len(result.output) == 1000 + (-1000) % len(key)
    assert len([s for s in result.steps if s.quizzable]) == TRACE_LIMIT // len(key)
    assert result.steps[-1].title == "Trace limit reached"


def test_random_keys():
    # Independent deterministic matrices exercise many determinants and signs.
    rng = random.Random(455)
    for size in (2, 3):
        checked = 0
        while checked < 30:
            raw = [[rng.randrange(26) for _ in range(size)] for _ in range(size)]
            try:
                key = module.validate_key(raw)
            except InvalidKey:
                continue
            text = "AbCdEf" * 3
            assert module.decrypt(module.encrypt(text, key).output, key).output == text
            test_inverse_identity_including_nonunit_pivots(key)
            checked += 1
    for _ in range(20):
        key = module.validate_key(module.random_key())
        assert determinant(key) % 2 and determinant(key) % 13


def test_application_endpoints():
    client = create_app().test_client()
    assert any(item["id"] == "hill" for item in client.get("/api/ciphers").get_json())
    raw = client.get("/api/ciphers/hill/random-key").get_json()["key"]
    assert client.post("/api/ciphers/hill/validate", json={"key": raw}).get_json()["ok"]
    for key, plain, cipher in [(KEY2, "HELP", "HIAT"), (KEY3, "ACT", "POH")]:
        for direction, source, expected in [("encrypt", plain, cipher), ("decrypt", cipher, plain)]:
            response = client.post(f"/api/ciphers/hill/{direction}", json={"key": key, "text": source})
            assert response.status_code == 200
            data = response.get_json()
            assert data["ok"] and data["output"] == expected and data["steps"]
            assert data["details"]["inverse"] == inverse_matrix(key)
    for endpoint in ("validate", "encrypt", "decrypt"):
        response = client.post(f"/api/ciphers/hill/{endpoint}", json={"key": [[2, 4], [2, 4]], "text": "HELP"})
        assert response.status_code == 400
        assert response.get_json()["ok"] is False
        assert "det(K)" in response.get_json()["error"]
