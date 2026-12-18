import pytest
from app import create_app, db
from app.models import User, Product


@pytest.fixture
def app():
    app = create_app()
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    with app.app_context():
        db.create_all()
        yield app
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def test_index(client):
    rv = client.get('/')
    assert rv.status_code == 200
    assert 'TATSUGI' in rv.data.decode('utf-8')


def test_login_page(client):
    rv = client.get('/auth/login')
    assert rv.status_code == 200
    assert 'Вход' in rv.data.decode('utf-8')


def test_register_page(client):
    rv = client.get('/auth/register')
    assert rv.status_code == 200
    assert 'Регистрация' in rv.data.decode('utf-8')


def test_shop_page(client):
    rv = client.get('/shop/')
    assert rv.status_code == 200
