from app import db
from flask_login import UserMixin
from datetime import datetime
import uuid


def generate_uuid():
    return str(uuid.uuid4())


class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id = db.Column(db.String(36), primary_key=True, default=generate_uuid)
    phone = db.Column(db.String(15), unique=True, nullable=False)
    email = db.Column(db.String(255))
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.Enum('federation', 'club', 'coach', 'parent', name='user_roles'), nullable=False)
    full_name = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)

    def get_id(self):
        return self.id


class Federation(db.Model):
    __tablename__ = 'federations'

    id = db.Column(db.String(36), primary_key=True, default=generate_uuid)
    user_id = db.Column(db.String(36), db.ForeignKey('users.id'), nullable=False)
    name = db.Column(db.String(255), nullable=False)
    region = db.Column(db.String(255))
    status = db.Column(db.Enum('bronze', 'silver', 'gold', 'platinum', name='fed_status'), default='bronze')
    bonus_balance = db.Column(db.Numeric(10, 2), default=0)
    annual_turnover = db.Column(db.Numeric(12, 2), default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship('User', backref='federation', uselist=False)
    clubs = db.relationship('Club', backref='federation', lazy='dynamic')

    @property
    def current_status(self):
        turnover = float(self.annual_turnover or 0)
        if turnover >= 700000:
            return 'platinum'
        if turnover >= 300000:
            return 'gold'
        if turnover >= 100000:
            return 'silver'
        return 'bronze'

    @property
    def status_display(self):
        return {'bronze': 'Bronze', 'silver': 'Silver', 'gold': 'Gold', 'platinum': 'Platinum'}[self.current_status]

    @property
    def next_status_target(self):
        targets = {'bronze': 100000, 'silver': 300000, 'gold': 700000, 'platinum': None}
        return targets[self.current_status]


class Club(db.Model):
    __tablename__ = 'clubs'

    id = db.Column(db.String(36), primary_key=True, default=generate_uuid)
    federation_id = db.Column(db.String(36), db.ForeignKey('federations.id'))
    user_id = db.Column(db.String(36), db.ForeignKey('users.id'), nullable=False)
    name = db.Column(db.String(255), nullable=False)
    city = db.Column(db.String(255))
    invite_code = db.Column(db.String(10), unique=True)
    discount_percent = db.Column(db.Numeric(3, 1), default=20.0)
    fund_balance = db.Column(db.Numeric(10, 2), default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship('User', backref='club', uselist=False)
    athletes = db.relationship('Athlete', backref='club', lazy='dynamic')
    coaches = db.relationship('Coach', backref='club', lazy='dynamic')

    @property
    def athletes_count(self):
        return self.athletes.count()

    @property
    def orders_count(self):
        return Order.query.filter_by(club_id=self.id).count()

    @property
    def turnover(self):
        """Оборот клуба — сумма оплаченных заказов (собственных и по ссылкам тренеров)."""
        from app.config import DIRECT_PURCHASE_BONUS_MODE
        return round(sum(float(o.total_amount) for o in self.orders if o.status == 'paid'), 2)

    @property
    def status_level(self):
        from app.config import club_status_for_turnover
        return club_status_for_turnover(self.turnover)

    @property
    def effective_discount(self):
        return self.status_level[0]

    @property
    def status_name(self):
        return self.status_level[1]

    @property
    def next_status(self):
        from app.config import next_club_tier
        return next_club_tier(self.turnover)


class Coach(db.Model):
    __tablename__ = 'coaches'

    id = db.Column(db.String(36), primary_key=True, default=generate_uuid)
    club_id = db.Column(db.String(36), db.ForeignKey('clubs.id'), nullable=False)
    user_id = db.Column(db.String(36), db.ForeignKey('users.id'), nullable=False)
    full_name = db.Column(db.String(255))
    referral_code = db.Column(db.String(10), unique=True)
    referral_balance = db.Column(db.Numeric(10, 2), default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship('User', backref='coach', uselist=False)

    @property
    def referral_link(self):
        return f'https://tatsugi.onrender.com/shop/t/{self.referral_code}'

    @property
    def orders_count(self):
        return Order.query.filter_by(coach_id=self.id).count()


class Athlete(db.Model):
    __tablename__ = 'athletes'

    id = db.Column(db.String(36), primary_key=True, default=generate_uuid)
    club_id = db.Column(db.String(36), db.ForeignKey('clubs.id'), nullable=False)
    full_name = db.Column(db.String(255), nullable=False)
    birth_year = db.Column(db.Integer)
    height_cm = db.Column(db.Integer)
    weight_kg = db.Column(db.Integer)
    gi_size = db.Column(db.String(10))
    belt_color = db.Column(db.String(20))
    parent_phone = db.Column(db.String(15))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Product(db.Model):
    __tablename__ = 'products'

    id = db.Column(db.String(36), primary_key=True, default=generate_uuid)
    sku = db.Column(db.String(50), unique=True)
    name = db.Column(db.String(255), nullable=False)
    category = db.Column(db.Enum('gi_kata', 'gi_kumite', 'belt', 'protective', 'merch', name='product_categories'))
    price = db.Column(db.Numeric(10, 2), nullable=False)
    old_price = db.Column(db.Numeric(10, 2))
    sizes = db.Column(db.JSON)
    description = db.Column(db.Text)
    features = db.Column(db.JSON)
    image = db.Column(db.String(255))
    gallery = db.Column(db.JSON)
    size_prices = db.Column(db.JSON)
    is_active = db.Column(db.Boolean, default=True)

    @property
    def gallery_images(self):
        images = self.gallery or ([self.image] if self.image else [])
        return [image for image in images if image]

    def price_for_size(self, size):
        """Возвращает цену варианта товара, если она зависит от размера."""
        return (self.size_prices or {}).get(str(size), self.price)

    @property
    def has_size_price_range(self):
        return bool(self.size_prices and len(set(self.size_prices.values())) > 1)

    @property
    def category_display(self):
        return {
            'gi_kata': 'Ката',
            'gi_kumite': 'Кумитэ',
            'belt': 'Пояса',
            'protective': 'Защита',
            'merch': 'Мерч',
        }.get(self.category, 'Экипировка')


class Order(db.Model):
    __tablename__ = 'orders'

    id = db.Column(db.String(36), primary_key=True, default=generate_uuid)
    athlete_id = db.Column(db.String(36), db.ForeignKey('athletes.id'))
    coach_id = db.Column(db.String(36), db.ForeignKey('coaches.id'))
    club_id = db.Column(db.String(36), db.ForeignKey('clubs.id'))
    federation_id = db.Column(db.String(36), db.ForeignKey('federations.id'))
    items = db.Column(db.JSON, nullable=False)
    total_amount = db.Column(db.Numeric(10, 2), nullable=False)
    discount_amount = db.Column(db.Numeric(10, 2), default=0)
    status = db.Column(db.Enum('pending', 'paid', 'shipped', 'delivered', 'cancelled', name='order_status'), default='pending')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    coach = db.relationship('Coach', backref='orders')
    club = db.relationship('Club', backref='orders')
    federation = db.relationship('Federation', backref='orders')


class FederationBonusLog(db.Model):
    __tablename__ = 'federation_bonus_log'

    id = db.Column(db.String(36), primary_key=True, default=generate_uuid)
    federation_id = db.Column(db.String(36), db.ForeignKey('federations.id'), nullable=False)
    order_id = db.Column(db.String(36), db.ForeignKey('orders.id'))
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    type = db.Column(db.Enum('accrual', 'spend', 'match', name='bonus_type'))
    comment = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    federation = db.relationship('Federation', backref='bonus_logs')


class InviteCode(db.Model):
    __tablename__ = 'invite_codes'
    id = db.Column(db.String(36), primary_key=True, default=generate_uuid)
    code = db.Column(db.String(20), unique=True, nullable=False)
    federation_id = db.Column(db.String(36), db.ForeignKey('federations.id'))
    club_id = db.Column(db.String(36), db.ForeignKey('clubs.id'))
    type = db.Column(db.Enum('club', 'coach', name='invite_type'), nullable=False)
    max_uses = db.Column(db.Integer, default=1)
    used_count = db.Column(db.Integer, default=0)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    federation = db.relationship('Federation', backref='invite_codes')
    club = db.relationship('Club', backref='invite_codes')
