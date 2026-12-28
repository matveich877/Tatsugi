import pytest
from app import create_app, db
from app.models import User, Product, Federation, Coach, Club, Order, InviteCode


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


def test_shop_page_has_twelve_real_products(client):
    rv = client.get('/shop/')
    assert rv.status_code == 200
    assert Product.query.filter_by(is_active=True).count() == 12


def test_demo_order_accrues_bonuses(client):
    client.get('/demo/login/parent')
    product = Product.query.filter_by(sku='TG-832824599903').first()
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
    assert float(federation.bonus_balance) == pytest.approx(federation_before + 2700 * 0.05)
    assert float(coach.referral_balance) == pytest.approx(coach_before + 2700 * 0.05)
    club = coach.club
    assert float(club.fund_balance) == pytest.approx(2700 * 0.02)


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


def test_club_direct_order_uses_20_discount_without_bonuses(client):
    client.get('/demo/login/club')
    product = Product.query.filter_by(sku='TG-832824599903').first()
    club = Club.query.first()
    federation = Federation.query.first()
    coach = Coach.query.first()
    federation_before = float(federation.bonus_balance)
    coach_before = float(coach.referral_balance)
    fund_before = float(club.fund_balance or 0)

    rv = client.post('/shop/order', data={
        'product_id': product.id,
        'size': '150',
        'qty': '1',
    }, follow_redirects=True)

    assert rv.status_code == 200
    order = Order.query.order_by(Order.created_at.desc()).first()
    assert order.club_id == club.id
    assert order.coach_id is None
    assert float(order.total_amount) == 2400  # скидка клуба 20% с 3000
    assert float(order.discount_amount) == 600
    # Прямая закупка со скидкой: бонусы не начисляются
    assert float(federation.bonus_balance) == pytest.approx(federation_before)
    assert float(coach.referral_balance) == pytest.approx(coach_before)
    assert float(club.fund_balance) == pytest.approx(fund_before)


def test_coach_direct_order_uses_10_discount_without_bonuses(client):
    client.get('/demo/login/coach')
    product = Product.query.filter_by(sku='TG-832824599903').first()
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
    assert float(order.total_amount) == 2700  # скидка тренера 10% с 3000
    assert float(order.discount_amount) == 300
    # Прямая закупка со скидкой: бонусы не начисляются
    assert float(federation.bonus_balance) == pytest.approx(federation_before)
    assert float(coach.referral_balance) == pytest.approx(coach_before)


def test_federation_direct_order_uses_30_discount_without_bonuses(client):
    client.get('/demo/login/federation')
    product = Product.query.filter_by(sku='TG-832824599903').first()
    federation = Federation.query.first()
    balance_before = float(federation.bonus_balance)
    turnover_before = float(federation.annual_turnover or 0)

    rv = client.post('/shop/order', data={
        'product_id': product.id,
        'size': '170',   # размер 170–200 стоит 3500
        'qty': '2',
    }, follow_redirects=True)

    assert rv.status_code == 200
    order = Order.query.order_by(Order.created_at.desc()).first()
    assert order.federation_id == federation.id
    assert order.club_id is None
    assert order.coach_id is None
    assert float(order.total_amount) == 4900   # 2 × 3500 со скидкой 30%
    assert float(order.discount_amount) == 2100
    # Прямая закупка со скидкой: бонусы и оборот фонда не меняются
    assert float(federation.bonus_balance) == pytest.approx(balance_before)
    assert float(federation.annual_turnover) == pytest.approx(turnover_before)


def test_interface_switch_opens_production_preview_and_returns_to_demo(client):
    rv = client.get('/interface/production?next=/', follow_redirects=True)
    html = rv.data.decode('utf-8')
    assert rv.status_code == 200
    assert 'Предпросмотр рабочей версии' in html
    assert 'Экипировка под вашу задачу' in html
    assert 'Быстрый вход' not in html

    rv = client.get('/interface/demo?next=/', follow_redirects=True)
    html = rv.data.decode('utf-8')
    assert 'Быстрый вход' in html
    assert 'Посмотрите систему изнутри' in html


def test_production_catalog_and_login_hide_demo_labels(client):
    client.get('/interface/production')
    catalog = client.get('/shop/').data.decode('utf-8')
    login = client.get('/auth/login').data.decode('utf-8')
    assert 'Официальная экипировка' in catalog
    assert 'Витрина демо' not in catalog
    assert 'Пароль: demo123' not in login


def test_federation_dashboard_shows_equipment_instead_of_only_money(client):
    client.get('/demo/login/federation')
    rv = client.get('/federation/dashboard')
    html = rv.data.decode('utf-8')
    assert rv.status_code == 200
    assert 'Цель: 10 × Кимоно базовое' in html
    assert '5 <span>из 10 комплектов</span>' in html
    assert 'до <strong>7 комплектов</strong>' in html
    assert 'Выбрать экипировку' in html


def test_federation_product_order_uses_correct_brand_match(client):
    client.get('/demo/login/federation')
    federation = Federation.query.first()
    product = Product.query.filter_by(sku='TG-832824599903').first()
    balance_before = float(federation.bonus_balance)

    rv = client.post('/federation/spend', data={
        'product_id': product.id,
        'size': '150',
        'qty': '2',
        'comment': 'Сборная',
    }, follow_redirects=True)

    assert rv.status_code == 200
    # Товар стоит 6000: федерация платит 4000, бренд добавляет 2000.
    assert float(federation.bonus_balance) == pytest.approx(balance_before - 4000)
    from app.models import FederationBonusLog
    spend_log = FederationBonusLog.query.filter_by(type='spend').order_by(FederationBonusLog.created_at.desc()).first()
    match_log = FederationBonusLog.query.filter_by(type='match').order_by(FederationBonusLog.created_at.desc()).first()
    assert float(spend_log.amount) == -4000
    assert float(match_log.amount) == 2000
    assert '2 × Кимоно базовое' in spend_log.comment


def test_federation_product_order_rejects_insufficient_fund(client):
    client.get('/demo/login/federation')
    federation = Federation.query.first()
    product = Product.query.filter_by(sku='TG-211681351153').first()
    balance_before = float(federation.bonus_balance)
    rv = client.post('/federation/spend', data={
        'product_id': product.id,
        'size': '150',
        'qty': '10',
    })
    assert rv.status_code == 400
    assert float(federation.bonus_balance) == pytest.approx(balance_before)


def test_production_home_is_a_separate_storefront_not_relabelled_demo(client):
    demo_html = client.get('/').data.decode('utf-8')
    assert 'data-bonus-lab' in demo_html
    assert 'Выбрать демо-роль' in demo_html

    client.get('/interface/production')
    production_html = client.get('/').data.decode('utf-8')
    assert 'Своя форма.' in production_html
    assert 'Экипировка под вашу задачу' in production_html
    assert 'Готовые комплекты для зала' in production_html
    assert 'Клуб покупает.' in production_html
    assert 'Не абстрактные баллы' in production_html
    assert 'Подключите клуб к единой системе' in production_html
    assert 'data-bonus-lab' not in production_html
    assert 'Выбрать демо-роль' not in production_html



def test_federation_creates_persistent_club_invitation_link(client):
    client.get('/demo/login/federation')
    federation = Federation.query.first()

    rv = client.post('/federation/invite-club', follow_redirects=True)

    assert rv.status_code == 200
    invite = InviteCode.query.filter_by(federation_id=federation.id, type='club')        .filter(InviteCode.code.like('CLB%')).one()
    html = rv.data.decode('utf-8')
    assert invite.max_uses == 1
    assert invite.used_count == 0
    assert f'/auth/register?invite={invite.code}' in html
    assert 'Скопируйте её и отправьте председателю клуба' in html
    assert 'data-copy-target="club-invite-1"' in html


def test_club_creates_persistent_coach_invitation_link(client):
    client.get('/demo/login/club')
    club = Club.query.first()

    rv = client.post('/club/coaches/invite', follow_redirects=True)

    assert rv.status_code == 200
    invite = InviteCode.query.filter_by(club_id=club.id, type='coach')        .filter(InviteCode.code.like('TRN%')).one()
    html = rv.data.decode('utf-8')
    assert invite.max_uses == 1
    assert f'/auth/register?invite={invite.code}' in html
    assert 'Скопируйте её и отправьте тренеру' in html
    assert 'data-copy-target="coach-invite-1"' in html


def test_invitation_link_prefills_role_and_code(client):
    client.get('/demo/login/club')
    club = Club.query.first()
    client.post('/club/coaches/invite')
    invite = InviteCode.query.filter_by(club_id=club.id, type='coach')        .filter(InviteCode.code.like('TRN%')).one()
    client.get('/auth/logout')

    rv = client.get(f'/auth/register?invite={invite.code}')
    html = rv.data.decode('utf-8')

    assert rv.status_code == 200
    assert '<option value="coach" selected>Тренер</option>' in html
    assert f'value="{invite.code}" readonly' in html
    assert 'Роль и код уже заполнены' in html


def test_coach_can_register_from_new_invitation_and_use_is_counted(client):
    client.get('/demo/login/club')
    club = Club.query.first()
    client.post('/club/coaches/invite')
    invite = InviteCode.query.filter_by(club_id=club.id, type='coach')        .filter(InviteCode.code.like('TRN%')).one()
    client.get('/auth/logout')

    rv = client.post('/auth/register', data={
        'role': 'coach',
        'full_name': 'Тренер По Ссылке',
        'phone': '+79999999997',
        'email': 'invited-coach@test.local',
        'password': 'secret1',
        'invite_code': invite.code,
    }, follow_redirects=True)

    assert rv.status_code == 200
    user = User.query.filter_by(phone='+79999999997').one()
    coach = Coach.query.filter_by(user_id=user.id).one()
    assert coach.club_id == club.id
    assert invite.used_count == 1
    reused = client.get(f'/auth/register?invite={invite.code}')
    assert 'недействительна или уже использована' in reused.data.decode('utf-8')



def test_federation_registration_requires_tatsugi_code(client):
    data = {
        'role': 'federation',
        'organization_name': 'Новая федерация',
        'city': 'Новокузнецк',
        'full_name': 'Представитель Федерации',
        'phone': '+79999999996',
        'password': 'secret1',
    }
    missing = client.post('/auth/register', data=data)
    assert missing.status_code == 400
    assert 'нужен действующий код Tatsugi' in missing.data.decode('utf-8')

    wrong = client.post('/auth/register', data={**data, 'invite_code': 'WRONG-CODE'})
    assert wrong.status_code == 400
    assert User.query.filter_by(phone='+79999999996').first() is None


def test_federation_registration_accepts_tatsugi_code(client):
    rv = client.post('/auth/register', data={
        'role': 'federation',
        'organization_name': 'Новая федерация',
        'city': 'Новокузнецк',
        'full_name': 'Представитель Федерации',
        'phone': '+79999999996',
        'password': 'secret1',
        'invite_code': 'TATSUGI-FED-2026',
    }, follow_redirects=True)

    assert rv.status_code == 200
    user = User.query.filter_by(phone='+79999999996').one()
    assert user.role == 'federation'
    assert Federation.query.filter_by(user_id=user.id).one().name == 'Новая федерация'


def test_catalog_contains_real_prices_and_local_product_photos(client):
    rv = client.get('/shop/')
    html = rv.data.decode('utf-8')
    assert rv.status_code == 200
    assert 'Кимоно базовое' in html
    assert 'Кимоно двухстороннее' in html
    assert '12500' in html
    assert '/static/products/TG-832824599903.svg' in html
    assert html.count('class="product-photo"') == 12


def test_kimono_order_uses_real_price_for_selected_size(client):
    client.get('/demo/login/parent')
    product = Product.query.filter_by(sku='TG-832824599903').one()

    rv = client.post('/shop/order', data={
        'product_id': product.id,
        'size': '180',
        'qty': '1',
        'referral_code': 'COACH001',
    }, follow_redirects=True)

    assert rv.status_code == 200
    order = Order.query.order_by(Order.created_at.desc()).first()
    assert order.items[0]['price'] == 3500
    assert float(order.discount_amount) == 350
    assert float(order.total_amount) == 3150



def test_all_products_have_existing_high_resolution_galleries(client, app):
    from pathlib import Path

    products = Product.query.filter_by(is_active=True).all()
    assert len(products) == 12
    assert sum(len(product.gallery_images) for product in products) == 20

    static_root = Path(app.static_folder)
    for product in products:
        assert product.gallery_images[0] == product.image
        for image in product.gallery_images:
            image_path = static_root / image
            assert image_path.is_file(), image
            svg = image_path.read_text()
            assert 'width="1254" height="1254"' in svg
            assert 'data:image/webp;base64,' in svg


def test_catalog_and_storefront_hide_technical_product_overlays(client):
    catalog = client.get('/shop/').data.decode('utf-8')
    assert '<span>TG-' not in catalog
    assert '<strong>01</strong>' not in catalog

    client.get('/interface/production')
    home = client.get('/').data.decode('utf-8')
    assert '<span>TG-' not in home
    assert '<strong>01</strong>' not in home


def test_product_gallery_controls_for_multiple_and_single_photos(client):
    kimono = Product.query.filter_by(sku='TG-832824599903').one()
    response = client.get(f'/shop/product/{kimono.id}')
    html = response.data.decode('utf-8')
    assert response.status_code == 200
    assert 'data-product-gallery' in html
    assert 'data-gallery-main-image' in html
    assert html.count('data-gallery-thumb') == 3
    assert 'aria-pressed="true"' in html
    assert 'Увеличить' in html
    assert 'js/gallery.js' in html
    assert 'css/photoswipe.css' in html

    guard = Product.query.filter_by(sku='TG-688855120903').one()
    single_html = client.get(f'/shop/product/{guard.id}').data.decode('utf-8')
    assert 'data-gallery-main-image' in single_html
    assert 'data-gallery-thumb' not in single_html
    assert 'data-full="/static/products/TG-688855120903.svg"' in single_html
