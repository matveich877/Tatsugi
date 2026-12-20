import os
from flask import Flask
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
    return User.query.get(user_id)


def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = os.environ.get('FLASK_SECRET_KEY', 'dev-key-change-me')
    app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///tatsugi.db')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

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

    @app.route('/')
    def index():
        from flask import render_template
        return render_template('index.html')

    with app.app_context():
        db.create_all()
        _seed_demo_data()

    return app


def _seed_demo_data():
    from app.models import User, Federation, Club, Coach, Athlete, Product, InviteCode

    if User.query.first():
        return

    products = [
        Product(sku='GI-KATA-001', name='Кимоно ката Core', category='gi_kata', price=4500,
                sizes='["110","120","130","140","150","160","170","180","190"]',
                description='Лаконичное кимоно для тренировок и соревнований.'),
        Product(sku='GI-KUMITE-001', name='Кимоно кумитэ Pro', category='gi_kumite', price=6500,
                sizes='["150","160","170","180","190"]',
                description='Профессиональное кимоно для кумитэ.'),
        Product(sku='BELT-WHITE', name='Пояс белый', category='belt', price=800,
                sizes='["220","240","260","280","300"]'),
        Product(sku='BELT-BLACK', name='Пояс чёрный', category='belt', price=1200,
                sizes='["280","300","320"]'),
        Product(sku='PROTECT-SET', name='Комплект защиты', category='protective', price=3500,
                sizes='["S","M","L","XL"]'),
        Product(sku='T-SHIRT-001', name='Футболка Tatsugi', category='merch', price=1500,
                sizes='["S","M","L","XL","XXL"]'),
    ]
    for p in products:
        db.session.add(p)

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

    club = Club(federation_id=federation.id, user_id=club_user.id,
                name='СК Вадо', city='Новокузнецк', invite_code='VADO2024',
                discount_percent=10.0)
    db.session.add(club)
    db.session.flush()

    coach = Coach(club_id=club.id, user_id=coach_user.id,
                  full_name='Иванов Сергей Петрович', referral_code='COACH001',
                  referral_balance=3240)
    db.session.add(coach)
    db.session.flush()

    athletes = [
        Athlete(club_id=club.id, full_name='Иванов Алексей', birth_year=2015, height_cm=145,
                weight_kg=38, gi_size='150', belt_color='жёлтый', parent_phone='+79130000001'),
        Athlete(club_id=club.id, full_name='Петрова Мария', birth_year=2016, height_cm=132,
                weight_kg=30, gi_size='140', belt_color='белый', parent_phone='+79130000002'),
        Athlete(club_id=club.id, full_name='Сидоров Дмитрий', birth_year=2014, height_cm=152,
                weight_kg=42, gi_size='160', belt_color='зелёный', parent_phone='+79130000003'),
    ]
    for a in athletes:
        db.session.add(a)

    invites = [
        InviteCode(code='FED2024', federation_id=federation.id, type='club', max_uses=10),
        InviteCode(code='COACH2024', club_id=club.id, type='coach', max_uses=5),
    ]
    for inv in invites:
        db.session.add(inv)

    db.session.commit()
    print('Демо-данные созданы')
