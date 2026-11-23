import pytest
from app import create_app
from ciphers.playfair import module as playfair
from core.types import InvalidKey

KEY = playfair.validate_key("playfair example")

def letters(text):
    return "".join(ch for ch in text.upper() if ch.isalpha())

def test_acceptance_vector():
    encrypted = playfair.encrypt("Hide the gold in the tree stump", KEY).output
    assert letters(encrypted) == "BMODZBXDNABEKUDMUIXMMOUVIF"
    decrypted = playfair.decrypt(encrypted, KEY).output
    assert letters(decrypted) == "HIDETHEGOLDINTHETREXESTUMP"

def test_key_matrix_and_j_handling():
    details = playfair.details(KEY)
    assert len(details["matrix"]) == 5 and all(len(row) == 5 for row in details["matrix"])
    assert all("J" not in row for row in details["matrix"])
    assert playfair.validate_key("jolly") == "IOLLY"

def test_pairs_and_trace_are_quizzable():
    result = playfair.encrypt("BALLOON", KEY)
    assert result.steps[1].output == "BA LX LO ON"
    assert result.steps[2].quizzable
    assert result.steps[2].state["first_row"] >= 0

def test_nonletters_case_and_fillers():
    encrypted = playfair.encrypt("Hide, J!", KEY).output
    assert ", " in encrypted and "!" in encrypted
    assert playfair.decrypt(encrypted, KEY).output[0].isupper()

def test_invalid_key_and_api():
    with pytest.raises(InvalidKey):
        playfair.validate_key("123 !")
    client = create_app().test_client()
    result = client.post("/api/ciphers/playfair/encrypt", json={"text": "Hide the gold in the tree stump", "key": "playfair example"})
    assert result.status_code == 200
    assert letters(result.get_json()["output"]) == "BMODZBXDNABEKUDMUIXMMOUVIF"
