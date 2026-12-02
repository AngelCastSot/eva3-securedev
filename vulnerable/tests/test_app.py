import os
import tempfile

os.environ.setdefault('DB_PATH', os.path.join(tempfile.gettempdir(), 'securedev_test_users.db'))

import pytest
from app import app


@pytest.fixture
def client():
    return app.test_client()


# ---------- Funcionalidad ----------
def test_health_responde_200(client):
    assert client.get('/health').status_code == 200


def test_usuario_valido_devuelve_un_resultado(client):
    r = client.get('/user?username=alice')
    assert r.status_code == 200
    assert len(r.get_json()) == 1


# ---------- Seguridad ----------
def test_sqli_clasica_no_expone_usuarios(client):
    r = client.get('/user', query_string={'username': "' OR '1'='1"})
    seguro = r.status_code == 400 or r.get_json() == []
    assert seguro, 'La inyección SQL devolvió datos de usuarios'


def test_sqli_union_no_expone_datos(client):
    r = client.get('/user', query_string={'username': "x' UNION SELECT 1,2,3,4,5--"})
    seguro = r.status_code == 400 or r.get_json() == []
    assert seguro


def test_respuesta_no_contiene_contrasenas(client):
    texto = client.get('/user?username=alice').get_data(as_text=True).lower()
    assert 'alice123' not in texto and 'password' not in texto


def test_secret_key_no_esta_hardcodeado(client):
    assert app.config['SECRET_KEY'] != 'super-secret-key-123'


def test_cabecera_nosniff(client):
    assert client.get('/').headers.get('X-Content-Type-Options') == 'nosniff'


def test_cabecera_csp(client):
    assert 'Content-Security-Policy' in client.get('/').headers


def test_cabecera_anticlickjacking(client):
    h = client.get('/').headers
    assert 'X-Frame-Options' in h or 'frame-ancestors' in h.get('Content-Security-Policy', '')
