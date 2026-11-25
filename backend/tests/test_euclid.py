import pytest

from app import create_app


def run(a, m):
    return create_app().test_client().post("/api/tools/euclid", json={"a": a, "m": m})


@pytest.mark.parametrize("a,m,expected", [(17, 3120, 2753), (15, 26, 7), (13, 26, None), (-3, 26, 17)])
def test_acceptance_values(a, m, expected):
    r = run(a, m)
    data = r.get_json()
    assert r.status_code == 200 and data["ok"] and data["inverse"] == expected
    assert a * data["x"] + m * data["y"] == data["gcd"]
    assert len(data["steps"]) == len(data["rows"])  # one step per table row
    for i, step in enumerate(data["steps"]):
        assert step["index"] == i and step["title"] and step["explanation"]
        assert set(step["state"]) == {"q", "r", "s", "t"}
        assert data["reduced"] * step["state"]["s"] + m * step["state"]["t"] == step["state"]["r"]


def test_no_inverse_message():
    data = run(13, 26).get_json()
    assert data["message"] == "No inverse because gcd(13, 26) = 13, not 1."


@pytest.mark.parametrize("body", [None, [], {}, {"a": 3}, {"a": 3, "m": 1}, {"a": 1.5, "m": 26}, {"a": True, "m": 26}])
def test_validation(body):
    r = create_app().test_client().post("/api/tools/euclid", json=body)
    assert r.status_code == 400 and r.get_json()["ok"] is False
