"""Скрипт для сброса и пересоздания демо-данных."""
from app import create_app, db
from app.models import User, Federation, Club, Coach, Athlete, Product
from werkzeug.security import generate_password_hash

app = create_app()

with app.app_context():
    db.drop_all()
    db.create_all()

    # Демо-продукты
    products = [
        Product(sku='GI-KATA-001', name='Кимоно ката Core', category='gi_kata', price=4500,
                sizes='["110","120","130","140","150","160","170","180","190"]'),
        Product(sku='GI-KUMITE-001', name='Кимоно кумитэ Pro', category='gi_kumite', price=6500,
                sizes='["150","160","170","180","190"]'),
        Product(sku='BELT-WHITE', name='Пояс белый', category='belt', price=800, sizes='["220","240","260","280","300"]'),
        Product(sku='BELT-BLACK', name='Пояс чёрный', category='belt', price=1200, sizes='["280","300","320"]'),
        Product(sku='PROTECT-SET', name='Комплект защиты', category='protective', price=3500, sizes='["S","M","L","XL"]'),
    ]
    for p in products:
        db.session.add(p)

    # Демо-пользователи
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

    # Демо-федерация
    federation = Federation(user_id=fed_user.id, name='Федерация каратэ Кузбасса',
                            region='Кемеровская область', bonus_balance=15000, annual_turnover=280000)
    db.session.add(federation)
    db.session.flush()

    # Демо-клуб
    club = Club(federation_id=federation.id, user_id=club_user.id,
                name='СК Вадо', city='Новокузнецк', invite_code='VADO2024',
                discount_percent=10.0)
    db.session.add(club)
    db.session.flush()

    # Демо-тренер
    coach = Coach(club_id=club.id, user_id=coach_user.id,
                  full_name='Иванов Сергей Петрович', referral_code='COACH001',
                  referral_balance=3240)
    db.session.add(coach)
    db.session.flush()

    # Демо-спортсмены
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

    db.session.commit()
    print('Демо-данные пересозданы')
    print('Логин: +79000000001, пароль: demo123')
