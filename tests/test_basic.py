import pytest
from app import create_app, db
from app.models import User, Product, Federation, Coach, Club, Order


@pytest.fixture
def app(monkeypatch):
    monkeypatch.setenv('DATABASE_URL', 'sqlite:///:memory:')
    app = create_app()
    app.config['TESTING'] = True
    with app.app_context():
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def test_index(client):
    rv = client.get('/')
    assert rv.status_code == 200
    assert 'TATSUGI' in rv.data.decode('utf-8')
    assert 'data-bonus-lab' in rv.data.decode('utf-8')


def test_login_page(client):
    rv = client.get('/auth/login')
    assert rv.status_code == 200
    assert 'Вход' in rv.data.decode('utf-8')


def test_register_page(client):
    rv = client.get('/auth/register')
    assert rv.status_code == 200
    assert 'Регистрация' in rv.data.decode('utf-8')


def test_shop_page_has_eight_products(client):
    rv = client.get('/shop/')
    assert rv.status_code == 200
    assert Product.query.filter_by(is_active=True).count() == 8


def test_demo_order_accrues_bonuses(client):
    client.get('/demo/login/parent')
    product = Product.query.filter_by(sku='GI-KATA-001').first()
    federation = Federation.query.first()
    coach = Coach.query.first()
    federation_before = float(federation.bonus_balance)
    coach_before = float(coach.referral_balance)

    rv = client.post('/shop/order', data={
        'product_id': product.id,
        'size': '150',
        'qty': '1',
        'referral_code': 'COACH001',
    }, follow_redirects=True)

    assert rv.status_code == 200
    assert 'Покупка сработала на всю команду' in rv.data.decode('utf-8')
    assert float(federation.bonus_balance) == pytest.approx(federation_before + 4050 * 0.05)
    assert float(coach.referral_balance) == pytest.approx(coach_before + 4050 * 0.07)


def test_demo_dashboards_open(client):
    for role in ('federation', 'club', 'coach'):
        client.get('/auth/logout')
        rv = client.get(f'/demo/login/{role}', follow_redirects=True)
        assert rv.status_code == 200
        assert 'TypeError' not in rv.data.decode('utf-8')


def test_club_registration_creates_profile(client):
    rv = client.post('/auth/register', data={
        'role': 'club',
        'organization_name': 'Тестовый клуб',
        'city': 'Новокузнецк',
        'full_name': 'Тест Тестов',
        'phone': '+79999999999',
        'email': 'club@test.local',
        'password': 'secret1',
        'invite_code': 'FED2024',
    }, follow_redirects=True)
    assert rv.status_code == 200
    user = User.query.filter_by(phone='+79999999999').first()
    club = Club.query.filter_by(user_id=user.id).first()
    assert club is not None
    assert club.federation_id == Federation.query.first().id


def test_coach_registration_requires_invite(client):
    rv = client.post('/auth/register', data={
        'role': 'coach',
        'full_name': 'Тест Тренер',
        'phone': '+79999999998',
        'password': 'secret1',
    })
    assert rv.status_code == 400
    assert User.query.filter_by(phone='+79999999998').first() is None


def test_club_can_rename(client):
    client.get('/demo/login/club')
    club = Club.query.first()
    rv = client.post('/club/settings', data={'name': 'СК «Новый Вадо»'}, follow_redirects=True)
    assert rv.status_code == 200
    assert club.name == 'СК «Новый Вадо»'
    assert 'СК «Новый Вадо»' in rv.data.decode('utf-8')


def test_club_direct_order_accrues_federation_bonus(client):
    client.get('/demo/login/club')
    product = Product.query.filter_by(sku='GI-KATA-001').first()
    club = Club.query.first()
    federation = Federation.query.first()
    coach = Coach.query.first()
    federation_before = float(federation.bonus_balance)
    coach_before = float(coach.referral_balance)

    rv = client.post('/shop/order', data={
        'product_id': product.id,
        'size': '150',
        'qty': '1',
    }, follow_redirects=True)

    assert rv.status_code == 200
    order = Order.query.order_by(Order.created_at.desc()).first()
    assert order.club_id == club.id
    assert order.coach_id is None
    assert float(order.total_amount) == 4050
    assert float(order.discount_amount) == 450
    assert float(federation.bonus_balance) == pytest.approx(federation_before + 4050 * 0.05)
    assert float(coach.referral_balance) == pytest.approx(coach_before)


def test_coach_direct_order_accrues_all_bonuses(client):
    client.get('/demo/login/coach')
    product = Product.query.filter_by(sku='GI-KATA-001').first()
    coach = Coach.query.first()
    federation = Federation.query.first()
    federation_before = float(federation.bonus_balance)
    coach_before = float(coach.referral_balance)

    rv = client.post('/shop/order', data={
        'product_id': product.id,
        'size': '150',
        'qty': '1',
    }, follow_redirects=True)

    assert rv.status_code == 200
    order = Order.query.order_by(Order.created_at.desc()).first()
    assert order.coach_id == coach.id
    assert order.club_id == coach.club_id
    assert float(order.total_amount) == 4050
    assert float(federation.bonus_balance) == pytest.approx(federation_before + 4050 * 0.05)
    assert float(coach.referral_balance) == pytest.approx(coach_before + 4050 * 0.07)
