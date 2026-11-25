import hashlib
import math

import pytest

from app import create_app
from core.types import TRACE_LIMIT
from labs import birthday


@pytest.mark.parametrize("people,expected", [(0, 0), (1, 0), (2, 1 / 365), (23, 0.5072972343), (366, 1)])
def test_birthday_probability(people, expected):
    assert birthday.collision_probability(people, 365) == pytest.approx(expected, abs=1e-10)


def test_probability_against_direct_product():
    for k in (5, 23, 50, 100, 365):
        direct = 1 - math.prod((365 - i) / 365 for i in range(k))
        assert birthday.collision_probability(k, 365) == pytest.approx(direct)


def test_prediction():
    info = birthday.prediction(16)
    assert info["possibilities"] == 65536
    assert info["predicted_attempts_50"] == pytest.approx(301.4169658)


@pytest.mark.parametrize("bits", [8, 9, 13, 16, 23, 24])
def test_exact_bit_truncation(bits):
    message = "known message"
    binary = "".join(f"{byte:08b}" for byte in hashlib.sha256(message.encode()).digest())
    assert birthday.truncated_hash(message, bits) == int(binary[:bits], 2)


@pytest.mark.parametrize("bits", [8, 9, 16, 24])
def test_real_collision_and_steps(bits, monkeypatch):
    monkeypatch.setattr(birthday.secrets, "token_hex", lambda _: "test-seed")
    data = birthday.find_collision(bits)
    assert data["ok"]
    first, second = data["messages"]
    assert first != second
    assert birthday.truncated_hash(first, bits) == birthday.truncated_hash(second, bits) == data["hash_value"]
    assert int(data["hash"], 16) == data["hash_value"]
    assert len(data["hash"]) == (bits + 3) // 4
    assert data["full_hashes"] == [hashlib.sha256(message.encode()).hexdigest() for message in (first, second)]
    assert data["full_hashes"][0] != data["full_hashes"][1]
    assert 2 <= data["attempts"] <= birthday.MAX_ATTEMPTS
    assert len(data["steps"]) <= TRACE_LIMIT + 4
    assert [step["index"] for step in data["steps"]] == list(range(len(data["steps"])))
    assert data["steps"][-1]["state"]["message_1"] == first
    assert data["steps"][-1]["state"]["message_2"] == second
    assert data["omitted_attempts"] == max(0, data["attempts"] - TRACE_LIMIT - 1)


def test_attempt_limit(monkeypatch):
    monkeypatch.setattr(birthday, "truncated_hash", lambda message, bits: int(message.rsplit(":", 1)[1]))
    data = birthday.find_collision(16, max_attempts=5)
    assert data["ok"] is False and data["attempts"] == 5
    assert "search limit" in data["error"]


@pytest.mark.parametrize("endpoint,field,invalid", [
    ("probability", "people", -1), ("probability", "people", 367),
    ("probability", "people", True), ("probability", "people", 2.5),
    ("predict", "bits", 3), ("predict", "bits", 25),
    ("attack", "bits", "16"), ("attack", "bits", False), ("attack", "bits", 16.0),
])
def test_invalid_parameters(endpoint, field, invalid):
    client = create_app().test_client()
    response = client.post(f"/api/labs/birthday/{endpoint}", json={field: invalid})
    assert response.status_code == 400
    assert response.get_json()["ok"] is False and response.get_json()["error"]


@pytest.mark.parametrize("endpoint", ["probability", "predict"])
@pytest.mark.parametrize("body", [{}, [], None, "text"])
def test_missing_or_non_object_body(endpoint, body):
    response = create_app().test_client().post(f"/api/labs/birthday/{endpoint}", json=body)
    assert response.status_code == 400 and response.get_json()["ok"] is False


def test_application_routes(monkeypatch):
    monkeypatch.setattr(birthday.secrets, "token_hex", lambda _: "endpoint-test")
    client = create_app().test_client()
    probability = client.post("/api/labs/birthday/probability", json={"people": 23}).get_json()
    assert probability["ok"] and probability["pairs"] == 253
    assert probability["probability"] == pytest.approx(0.5072972343)
    assert len(probability["curve"]) == 101
    values = [p["probability"] for p in probability["curve"]]
    assert values == sorted(values) and all(0 <= p <= 1 for p in values)
    prediction = client.post("/api/labs/birthday/predict", json={"bits": 16}).get_json()
    assert prediction["ok"] and prediction["possibilities"] == 65536
    response = client.post("/api/labs/birthday/attack", json={"bits": 16})
    assert response.status_code == 200
    result = response.get_json()
    assert result["ok"] and result["bits"] == 16 and result["steps"]
    assert birthday.truncated_hash(result["messages"][0], 16) == birthday.truncated_hash(result["messages"][1], 16)
    assert {c["id"] for c in client.get("/api/ciphers").get_json()} >= {"hill", "caesar"}


def test_search_limit_is_a_valid_experiment(monkeypatch):
    # Preserve main's bounded-search contract: a completed experiment without
    # a collision is a successful request, rather than an API/server error.
    monkeypatch.setattr(birthday, "fingerprint", lambda message, bits: int(message.rsplit(":", 1)[1]))
    response = create_app().test_client().post("/api/labs/birthday/attack", json={"bits": 16, "maxAttempts": 5})
    assert response.status_code == 200
    data = response.get_json()
    assert data["ok"] and not data["found"] and data["attempts"] == 5
    assert data["collision"] is None and data["full_hashes"] == []
    assert data["steps"][-1]["title"] == "Search limit reached"


def test_existing_and_added_fields_agree():
    response = create_app().test_client().post("/api/labs/birthday/attack", json={"bits": 4, "maxAttempts": 17, "prefix": "CLASS"})
    data = response.get_json()
    assert data["ok"] and data["found"]
    assert data["space"] == data["possibilities"] == 16
    assert data["approximate50"] == math.ceil(data["predicted_attempts_50"])
    assert data["collision"]["first"]["message"] == data["messages"][0]
    assert data["collision"]["second"]["message"] == data["messages"][1]
    assert all(message.startswith("CLASS:") for message in data["messages"])
    assert int(data["collision"]["first"]["fingerprint"], 2) == data["hash_value"] == int(data["hash"], 16)
    assert data["probability_at_attempts"] >= data["probabilityApprox"]


@pytest.mark.parametrize("bits", [4, 9, 24])
def test_prediction_supports_all_main_hash_sizes(bits):
    data = create_app().test_client().post("/api/labs/birthday/predict", json={"bits": bits}).get_json()
    assert data["ok"] and data["possibilities"] == 2 ** bits


def test_attack_defaults_remain_supported():
    data = create_app().test_client().post("/api/labs/birthday/attack", json={}).get_json()
    assert data["ok"] and data["bits"] == 12 and data["attempts"] <= 5000
    assert data["samples"][0]["message"].startswith("MISSION:")
