from app import create_app
from core.mathx import extended_gcd, gcd, mod_inverse
from core.text import extract_letters, rebuild


def test_math():
    assert gcd(48, 18) == 6
    assert mod_inverse(17, 3120) == 2753
    assert mod_inverse(15, 26) == 7
    assert mod_inverse(13, 26) is None
    g, x, y, rows = extended_gcd(240, 46)
    assert g == 2 and 240 * x + 46 * y == 2 and len(rows) > 2


def test_text_round_trip():
    letters, template = extract_letters("Hi, Bob!\nOK 42")
    assert letters == [7, 8, 1, 14, 1, 14, 10]
    assert rebuild(template, letters) == "Hi, Bob!\nOK 42"


def test_rebuild_padding():
    letters, template = extract_letters("ab c")
    assert rebuild(template, [23, 24, 25, 0, 1]) == "xy zAB"


def test_api_caesar():
    client = create_app().test_client()
    assert any(c["id"] == "caesar" for c in client.get("/api/ciphers").get_json())
    r = client.post("/api/ciphers/caesar/encrypt", json={"text": "Hello, World!", "key": {"shift": 3}}).get_json()
    assert r["output"] == "Khoor, Zruog!" and r["steps"][1]["quizzable"]
    r = client.post("/api/ciphers/caesar/decrypt", json={"text": "Khoor, Zruog!", "key": {"shift": 3}}).get_json()
    assert r["output"] == "Hello, World!"
    bad = client.post("/api/ciphers/caesar/encrypt", json={"text": "x", "key": {"shift": 99}})
    assert bad.status_code == 400 and bad.get_json()["ok"] is False
    client.post("/api/attempts", json={"mode": "practice", "cipherId": "caesar", "correct": 3, "total": 4, "timeMs": 900})
    assert client.get("/api/attempts").get_json()[-1]["correct"] == 3
