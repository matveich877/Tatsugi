import os
from flask import Flask, render_template, redirect, url_for, request, session
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from dotenv import load_dotenv

load_dotenv()

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = 'auth.login'
login_manager.login_message = 'Войдите для доступа к кабинету.'


@login_manager.user_loader
def load_user(user_id):
    from app.models import User
    return db.session.get(User, user_id)


def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = os.environ.get('FLASK_SECRET_KEY', 'dev-key-change-me')
    app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///tatsugi.db')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['MAX_CONTENT_LENGTH'] = 2 * 1024 * 1024
    app.config['FEDERATION_REGISTRATION_CODE'] = os.environ.get(
        'FEDERATION_REGISTRATION_CODE', 'TATSUGI-FED-2026'
    )

    db.init_app(app)
    login_manager.init_app(app)

    from app.routes.auth import auth_bp
    from app.routes.federation import federation_bp
    from app.routes.club import club_bp
    from app.routes.coach import coach_bp
    from app.routes.shop import shop_bp
    from app.routes.admin import admin_bp
    from app.routes.demo import demo_bp

    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(federation_bp, url_prefix='/federation')
    app.register_blueprint(club_bp, url_prefix='/club')
    app.register_blueprint(coach_bp, url_prefix='/coach')
    app.register_blueprint(shop_bp, url_prefix='/shop')
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(demo_bp, url_prefix='/demo')

    @app.context_processor
    def interface_context():
        mode = session.get('interface_mode', 'demo')
        if mode not in ('demo', 'production'):
            mode = 'demo'
        return {'interface_mode': mode, 'is_demo': mode == 'demo'}

    @app.route('/interface/<mode>')
    def switch_interface(mode):
        if mode not in ('demo', 'production'):
            return redirect(url_for('index'))
        session['interface_mode'] = mode
        next_url = request.args.get('next', '')
        if next_url.startswith('/') and not next_url.startswith('//'):
            return redirect(next_url)
        return redirect(url_for('index'))

    @app.route('/')
    def index():
        if session.get('interface_mode') == 'production':
            from app.models import Product
            preferred_skus = ['TG-832824599903', 'TG-211681351153', 'TG-434254522733', 'TG-403547258263']
            products = Product.query.filter(Product.is_active, Product.sku.in_(preferred_skus)).all()
            products_by_sku = {product.sku: product for product in products}
            featured_products = [products_by_sku[sku] for sku in preferred_skus if sku in products_by_sku]
            return render_template('home_production.html', featured_products=featured_products)
        return render_template('index.html')

    with app.app_context():
        db.create_all()
        _ensure_sqlite_schema()
        _ensure_club_schema()
        _seed_demo_data()

    return app


def _ensure_sqlite_schema():
    """Безопасно добавляет новые поля в существующую SQLite-базу демо."""
    if db.engine.dialect.name != 'sqlite':
        return
    from sqlalchemy import inspect, text
    columns = {column['name'] for column in inspect(db.engine).get_columns('products')}
    additions = {
        'old_price': 'NUMERIC(10, 2)',
        'description': 'TEXT',
        'features': 'JSON',
        'image': 'VARCHAR(255)',
        'size_prices': 'JSON',
        'gallery': 'JSON',
    }
    with db.engine.begin() as connection:
        for name, column_type in additions.items():
            if name not in columns:
                connection.execute(text(f'ALTER TABLE products ADD COLUMN {name} {column_type}'))


def _ensure_club_schema():
    """Безопасно добавляет новые поля в таблицу clubs существующей SQLite-базы."""
    if db.engine.dialect.name != 'sqlite':
        return
    from sqlalchemy import inspect, text
    columns = {column['name'] for column in inspect(db.engine).get_columns('clubs')}
    if 'fund_balance' not in columns:
        with db.engine.begin() as connection:
            connection.execute(text('ALTER TABLE clubs ADD COLUMN fund_balance NUMERIC(10, 2)'))


def _seed_demo_data():
    from app.models import User, Federation, Club, Coach, Athlete, Product, InviteCode

    products = [   {   'sku': 'TG-832824599903',
        'name': 'Кимоно базовое',
        'category': 'gi_kata',
        'price': 3000,
        'old_price': None,
        'sizes': [   '100',
                     '110',
                     '120',
                     '130',
                     '135',
                     '140',
                     '145',
                     '150',
                     '155',
                     '160',
                     '165',
                     '170',
                     '175',
                     '180',
                     '185',
                     '190',
                     '195',
                     '200'],
        'description': 'Кимоно базовое Tatsugi для тренировок и соревнований по каратэ.',
        'features': ['Цвет: Белый'],
        'image': 'products/TG-832824599903.svg',
        'gallery': ['products/TG-832824599903.svg', 'products/TG-832824599903-02.svg', 'products/TG-832824599903-03.svg'],
        'size_prices': {   '100': 3000,
                           '110': 3000,
                           '120': 3000,
                           '130': 3000,
                           '135': 3000,
                           '140': 3000,
                           '145': 3000,
                           '150': 3000,
                           '155': 3000,
                           '160': 3000,
                           '165': 3000,
                           '170': 3500,
                           '175': 3500,
                           '180': 3500,
                           '185': 3500,
                           '190': 3500,
                           '195': 3500,
                           '200': 3500}},
    {   'sku': 'TG-211681351153',
        'name': 'Кимоно двухстороннее',
        'category': 'gi_kumite',
        'price': 12500,
        'old_price': None,
        'sizes': ['140', '145', '150', '155', '160', '165', '170', '175', '180', '185', '190', '195', '200'],
        'description': 'Кимоно двухстороннее Tatsugi для тренировок и соревнований по каратэ.',
        'features': ['Цвет: Цветное'],
        'image': 'products/TG-211681351153.svg',
        'gallery': ['products/TG-211681351153.svg', 'products/TG-211681351153-02.svg', 'products/TG-211681351153-03.svg'],
        'size_prices': None},
    {   'sku': 'TG-434254522733',
        'name': 'Накладки на руки — красный',
        'category': 'protective',
        'price': 2200,
        'old_price': None,
        'sizes': ['S', 'M', 'L', 'XL'],
        'description': 'Накладки на руки — красный Tatsugi для тренировок и соревнований по каратэ.',
        'features': ['Цвет: Красный'],
        'image': 'products/TG-434254522733.svg',
        'gallery': ['products/TG-434254522733.svg'],
        'size_prices': None},
    {   'sku': 'TG-168707468683',
        'name': 'Накладки на руки — синий',
        'category': 'protective',
        'price': 2200,
        'old_price': None,
        'sizes': ['S', 'M', 'L', 'XL'],
        'description': 'Накладки на руки — синий Tatsugi для тренировок и соревнований по каратэ.',
        'features': ['Цвет: Синий'],
        'image': 'products/TG-168707468683.svg',
        'gallery': ['products/TG-168707468683.svg'],
        'size_prices': None},
    {   'sku': 'TG-854436872653',
        'name': 'Комплект защиты на ноги — красный',
        'category': 'protective',
        'price': 4000,
        'old_price': None,
        'sizes': ['XS', 'S', 'M', 'L', 'XL'],
        'description': 'Комплект защиты на ноги — красный Tatsugi для тренировок и соревнований по каратэ.',
        'features': ['Цвет: Красный'],
        'image': 'products/TG-854436872653.svg',
        'gallery': ['products/TG-854436872653.svg'],
        'size_prices': None},
    {   'sku': 'TG-184178093243',
        'name': 'Комплект защиты на ноги — синий',
        'category': 'protective',
        'price': 4000,
        'old_price': None,
        'sizes': ['XS', 'S', 'M', 'L', 'XL'],
        'description': 'Комплект защиты на ноги — синий Tatsugi для тренировок и соревнований по каратэ.',
        'features': ['Цвет: Синий'],
        'image': 'products/TG-184178093243.svg',
        'gallery': ['products/TG-184178093243.svg'],
        'size_prices': None},
    {   'sku': 'TG-344173124633',
        'name': 'Футы на стопы — красный',
        'category': 'protective',
        'price': 2500,
        'old_price': None,
        'sizes': ['XS', 'S', 'M', 'L', 'XL'],
        'description': 'Футы на стопы — красный Tatsugi для тренировок и соревнований по каратэ.',
        'features': ['Цвет: Красный'],
        'image': 'products/TG-344173124633.svg',
        'gallery': ['products/TG-344173124633.svg'],
        'size_prices': None},
    {   'sku': 'TG-590257374463',
        'name': 'Футы на стопы — синий',
        'category': 'protective',
        'price': 2500,
        'old_price': None,
        'sizes': ['XS', 'S', 'M', 'L', 'XL'],
        'description': 'Футы на стопы — синий Tatsugi для тренировок и соревнований по каратэ.',
        'features': ['Цвет: Синий'],
        'image': 'products/TG-590257374463.svg',
        'gallery': ['products/TG-590257374463.svg'],
        'size_prices': None},
    {   'sku': 'TG-688855120903',
        'name': 'Жилет на кимоно',
        'category': 'protective',
        'price': 4500,
        'old_price': None,
        'sizes': ['S', 'M', 'L'],
        'description': 'Жилет на кимоно Tatsugi для тренировок и соревнований по каратэ.',
        'features': [],
        'image': 'products/TG-688855120903.svg',
        'gallery': ['products/TG-688855120903.svg'],
        'size_prices': None},
    {   'sku': 'TG-402822224473',
        'name': 'Жилет тонкий',
        'category': 'protective',
        'price': 2500,
        'old_price': None,
        'sizes': ['M', 'L', 'XL'],
        'description': 'Жилет тонкий Tatsugi для тренировок и соревнований по каратэ.',
        'features': ['Цвет: Белый'],
        'image': 'products/TG-402822224473.svg',
        'gallery': ['products/TG-402822224473.svg'],
        'size_prices': None},
    {   'sku': 'TG-480485278203',
        'name': 'Шлем',
        'category': 'protective',
        'price': 5800,
        'old_price': None,
        'sizes': ['S', 'M', 'L'],
        'description': 'Шлем Tatsugi для тренировок и соревнований по каратэ.',
        'features': ['Цвет: Белый'],
        'image': 'products/TG-480485278203.svg',
        'gallery': ['products/TG-480485278203.svg', 'products/TG-480485278203-02.svg'],
        'size_prices': None},
    {   'sku': 'TG-403547258263',
        'name': 'Пояс красный / синий',
        'category': 'belt',
        'price': 550,
        'old_price': None,
        'sizes': ['240', '260', '280', '300'],
        'description': 'Пояс красный / синий Tatsugi для тренировок и соревнований по каратэ.',
        'features': ['Цвет: красный / синий'],
        'image': 'products/TG-403547258263.svg',
        'gallery': ['products/TG-403547258263.svg', 'products/TG-403547258263-02.svg', 'products/TG-403547258263-03.svg', 'products/TG-403547258263-04.svg'],
        'size_prices': None}]

    for item in products:
        product = Product.query.filter_by(sku=item['sku']).first()
        if product:
            for key, value in item.items():
                setattr(product, key, value)
        else:
            db.session.add(Product(**item))
    active_skus = [item['sku'] for item in products]
    Product.query.filter(~Product.sku.in_(active_skus)).update({'is_active': False}, synchronize_session=False)
    db.session.commit()

    if User.query.first():
        return

    from werkzeug.security import generate_password_hash
    pwd = generate_password_hash('demo123')

    fed_user = User(phone='+79000000001', email='fed@tatsugi.ru', password_hash=pwd,
                    role='federation', full_name='Президент Федерации')
    club_user = User(phone='+79000000002', email='club@tatsugi.ru', password_hash=pwd,
                     role='club', full_name='Председатель клуба')
    coach_user = User(phone='+79000000003', email='coach@tatsugi.ru', password_hash=pwd,
                      role='coach', full_name='Тренер Иванов')
    parent_user = User(phone='+79000000004', email='parent@tatsugi.ru', password_hash=pwd,
                       role='parent', full_name='Родитель Петрова')
    db.session.add_all([fed_user, club_user, coach_user, parent_user])
    db.session.flush()

    federation = Federation(user_id=fed_user.id, name='Федерация каратэ Кузбасса',
                            region='Кемеровская область', bonus_balance=15000, annual_turnover=280000)
    db.session.add(federation)
    db.session.flush()

    club = Club(federation_id=federation.id, user_id=club_user.id, name='СК Вадо', city='Новокузнецк',
                invite_code='VADO2024', discount_percent=20.0)
    db.session.add(club)
    db.session.flush()

    coach = Coach(club_id=club.id, user_id=coach_user.id, full_name='Иванов Сергей Петрович',
                  referral_code='COACH001', referral_balance=3240)
    db.session.add(coach)

    athletes = [
        Athlete(club_id=club.id, full_name='Иванов Алексей', birth_year=2015, height_cm=145,
                weight_kg=38, gi_size='150', belt_color='жёлтый', parent_phone='+79130000001'),
        Athlete(club_id=club.id, full_name='Петрова Мария', birth_year=2016, height_cm=132,
                weight_kg=30, gi_size='140', belt_color='белый', parent_phone='+79130000002'),
        Athlete(club_id=club.id, full_name='Сидоров Дмитрий', birth_year=2014, height_cm=152,
                weight_kg=42, gi_size='160', belt_color='зелёный', parent_phone='+79130000003'),
    ]
    db.session.add_all(athletes)
    db.session.add_all([
        InviteCode(code='FED2024', federation_id=federation.id, type='club', max_uses=10),
        InviteCode(code='COACH2024', club_id=club.id, type='coach', max_uses=5),
    ])
    db.session.commit()
