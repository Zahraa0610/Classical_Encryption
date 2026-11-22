import pytest
from app import create_app
from ciphers.vigenere import module as vigenere
from core.types import InvalidKey

KEY = vigenere.validate_key("LEMON")

def test_acceptance_vector():
    assert vigenere.encrypt("ATTACKATDAWN", KEY).output == "LXFOPVEFRNHR"
    assert vigenere.decrypt("LXFOPVEFRNHR", KEY).output == "ATTACKATDAWN"

def test_case_punctuation_and_key_advances_only_on_letters():
    encrypted = vigenere.encrypt("Attack at dawn!", KEY).output
    assert encrypted == "Lxfopv ef rnhr!"
    assert vigenere.decrypt(encrypted, KEY).output == "Attack at dawn!"

def test_key_is_cleaned_and_invalid_key_rejected():
    assert vigenere.validate_key("Le-mon 123") == "LEMON"
    with pytest.raises(InvalidKey):
        vigenere.validate_key(" 123 !")

def test_trace_and_limit():
    result = vigenere.encrypt("ATTACK", KEY)
    assert result.steps[0].output == "LEMON"
    assert result.steps[1].state["key_stream"] == "LEMONL"
    assert result.steps[2].quizzable and result.steps[2].output == "L"
    assert len(vigenere.encrypt("A" * 100, KEY).steps) == 2 + 40

def test_api():
    client = create_app().test_client()
    result = client.post("/api/ciphers/vigenere/encrypt", json={"text": "ATTACKATDAWN", "key": "LEMON"})
    assert result.status_code == 200 and result.get_json()["output"] == "LXFOPVEFRNHR"
