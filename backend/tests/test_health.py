from fastapi.testclient import TestClient
from app.main import app
from app.core import config
client = TestClient(app)
def test_root():
    assert client.get('/').status_code == 200
def test_health():
    r = client.get('/api/v1/health')
    assert r.status_code == 200
    assert r.json() == {'status':'healthy','service':config.APP_NAME,'version':config.VERSION,'environment':config.ENV}
def test_unknown():
    assert client.get('/missing').status_code == 404
def test_cors():
    r = client.options('/api/v1/health', headers={'Origin':config.ORIGIN,'Access-Control-Request-Method':'GET'})
    assert r.status_code == 200
    assert r.headers['access-control-allow-origin'] == config.ORIGIN
def test_disallowed_origin():
    r = client.options('/api/v1/health', headers={'Origin':'https://untrusted.example','Access-Control-Request-Method':'GET'})
    assert r.status_code == 400
    assert 'access-control-allow-origin' not in r.headers
