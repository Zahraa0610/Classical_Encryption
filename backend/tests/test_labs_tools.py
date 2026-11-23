import hashlib
import pytest
from app import create_app
from labs.birthday import fingerprint, search_collision


def test_collision_is_real():
    result = search_collision(4, 17)
    assert result['found'] and 2 <= result['attempts'] <= 17
    first, second = result['collision']['first'], result['collision']['second']
    assert first['message'] != second['message']
    assert first['fingerprint'] == second['fingerprint']
    for sample in (first, second):
        expected = format(int(hashlib.sha256(sample['message'].encode()).hexdigest()[0], 16), '04b')
        assert sample['fingerprint'] == expected
        assert fingerprint(sample['message'], 4) == int(expected, 2)


def test_no_collision_respects_limit(monkeypatch):
    monkeypatch.setattr('labs.birthday.fingerprint', lambda message, bits: int(message.rsplit(':', 1)[1]))
    result = search_collision(8, 10)
    assert not result['found'] and result['attempts'] == result['unique'] == 10
    assert result['collision'] is None


def test_birthday_endpoint():
    response = create_app().test_client().post('/api/labs/birthday/attack', json={'bits': 4, 'maxAttempts': 17})
    assert response.status_code == 200
    data = response.get_json()
    assert data['ok'] and data['found'] and data['space'] == 16
    assert 0 <= data['probabilityApprox'] <= 1


@pytest.mark.parametrize('body', [[], None, {'bits': True}, {'bits': 25}, {'bits': 3}, {'bits': 8.5}, {'maxAttempts': 20001}, {'maxAttempts': 1}, {'maxAttempts': False}, {'prefix': ''}, {'prefix': []}, {'prefix': 'x' * 61}])
def test_birthday_validation(body):
    response = create_app().test_client().post('/api/labs/birthday/attack', json=body)
    assert response.status_code == 400 and response.get_json()['ok'] is False


@pytest.mark.parametrize('a,m,expected', [(15,26,7), (17,3120,2753), (-3,26,17), (0,26,None), (13,26,None), (53,26,1), (1,2,1), (-26,26,None)])
def test_euclid_inverse_and_bezout(a, m, expected):
    response = create_app().test_client().post('/api/tools/euclid/inverse', json={'a': a, 'modulus': m})
    assert response.status_code == 200
    data = response.get_json()
    assert data['inverse'] == expected
    assert a * data['x'] + m * data['y'] == data['gcd']
    for row in data['rows']:
        assert data['reduced'] * row['s'] + m * row['t'] == row['r']
    if expected is not None:
        assert a * expected % m == 1


@pytest.mark.parametrize('body', [[], None, {}, {'a':True,'modulus':26}, {'a':3.5,'modulus':26}, {'a':3,'modulus':1}, {'a':3,'modulus':False}, {'a':10**13,'modulus':26}, {'a':3,'modulus':10**13}])
def test_euclid_validation(body):
    response = create_app().test_client().post('/api/tools/euclid/inverse', json=body)
    assert response.status_code == 400 and response.get_json()['ok'] is False
