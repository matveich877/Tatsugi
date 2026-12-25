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
            preferred_skus = ['GI-KATA-001', 'GI-KUMITE-001', 'GI-KATA-JUNIOR', 'PROTECT-SET']
            products = Product.query.filter(Product.is_active, Product.sku.in_(preferred_skus)).all()
            products_by_sku = {product.sku: product for product in products}
            featured_products = [products_by_sku[sku] for sku in preferred_skus if sku in products_by_sku]
            return render_template('home_production.html', featured_products=featured_products)
        return render_template('index.html')

    with app.app_context():
        db.create_all()
        _ensure_sqlite_schema()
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
    }
    with db.engine.begin() as connection:
        for name, column_type in additions.items():
            if name not in columns:
                connection.execute(text(f'ALTER TABLE products ADD COLUMN {name} {column_type}'))


def _seed_demo_data():
    from app.models import User, Federation, Club, Coach, Athlete, Product, InviteCode

    products = [
        dict(sku='GI-KATA-001', name='Кимоно ката Core', category='gi_kata', price=4500, old_price=4900,
             sizes=['110', '120', '130', '140', '150', '160', '170', '180', '190'],
             description='Плотное кимоно для уверенной работы в ката и регулярных тренировок.',
             features=['Плотная хлопковая ткань', 'Усиленные швы', 'Размеры 110–190']),
        dict(sku='GI-KUMITE-001', name='Кимоно кумитэ Pro', category='gi_kumite', price=6500, old_price=6900,
             sizes=['140', '150', '160', '170', '180', '190'],
             description='Лёгкое кимоно для скоростной работы и соревнований по кумитэ.',
             features=['Лёгкая дышащая ткань', 'Свобода движений', 'Размеры 140–190']),
        dict(sku='GI-KATA-JUNIOR', name='Кимоно Start для новичков', category='gi_kata', price=3900, old_price=None,
             sizes=['100', '110', '120', '130', '140', '150'],
             description='Первое кимоно для ребёнка: простое в уходе и комфортное на каждой тренировке.',
             features=['Мягкая ткань', 'Белый пояс в комплекте', 'Детские размеры']),
        dict(sku='BELT-WHITE', name='Пояс белый', category='belt', price=800, old_price=None,
             sizes=['220', '240', '260', '280', '300'], description='Пояс для первых тренировок и аттестаций.',
             features=['Плотная основа', 'Ровная строчка', 'Длина 220–300 см']),
        dict(sku='BELT-BLACK', name='Пояс чёрный', category='belt', price=1200, old_price=None,
             sizes=['260', '280', '300', '320'], description='Чёрный пояс с аккуратной фактурной строчкой.',
             features=['Плотное плетение', 'Фактурная строчка', 'Длина 260–320 см']),
        dict(sku='PROTECT-SET', name='Комплект защиты', category='protective', price=3500, old_price=3900,
             sizes=['S', 'M', 'L', 'XL'], description='Базовый комплект защиты для тренировок в контакте.',
             features=['Накладки на голень', 'Защита кисти', 'Размеры S–XL']),
        dict(sku='T-SHIRT-001', name='Футболка Tatsugi', category='merch', price=1500, old_price=None,
             sizes=['S', 'M', 'L', 'XL', 'XXL'], description='Футболка для спортсменов, тренеров и болельщиков.',
             features=['Хлопок', 'Принт Tatsugi', 'Унисекс']),
        dict(sku='HOODIE-001', name='Худи Tatsugi Team', category='merch', price=3500, old_price=3900,
             sizes=['S', 'M', 'L', 'XL', 'XXL'], description='Тёплое худи для выездов и единого образа команды.',
             features=['Мягкий футер', 'Карман-кенгуру', 'Подходит для нанесения эмблемы']),
    ]

    for item in products:
        product = Product.query.filter_by(sku=item['sku']).first()
        if product:
            for key, value in item.items():
                setattr(product, key, value)
        else:
            db.session.add(Product(**item))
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
                invite_code='VADO2024', discount_percent=10.0)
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
