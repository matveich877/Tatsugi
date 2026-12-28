from flask import Blueprint, render_template, redirect, url_for, flash, request, send_file
from flask_login import login_required, current_user
from app import db
from app.models import Coach, Order, Product
from app.config import TRAINER_BONUS
from functools import wraps
import qrcode
import io

coach_bp = Blueprint('coach', __name__)


def coach_required(f):
    @wraps(f)
    @login_required
    def decorated(*args, **kwargs):
        if current_user.role != 'coach':
            flash('Доступ только для тренеров', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated


@coach_bp.route('/')
@coach_bp.route('/dashboard')
@coach_required
def dashboard():
    coach = Coach.query.filter_by(user_id=current_user.id).first_or_404()

    orders = Order.query.filter_by(coach_id=coach.id).order_by(Order.created_at.desc()).all()
    orders_count = len(orders)
    total_earned = sum(float(o.total_amount) * TRAINER_BONUS for o in orders if o.status == 'paid')

    # Блок «накопленная выгода»: баланс фонда в эквиваленте экипировки
    balance = float(coach.referral_balance or 0)
    benefit = None
    primary = Product.query.filter_by(sku='TG-832824599903', is_active=True).first()
    pads = Product.query.filter_by(sku='TG-434254522733', is_active=True).first()
    belt = Product.query.filter_by(sku='TG-480485278203', is_active=True).first()
    equivalents = []
    if primary:
        n = int(balance // float(primary.price))
        if n:
            equivalents.append(f'{n} × {primary.name.lower()}')
    if pads:
        n = int(balance // float(pads.price))
        if n:
            equivalents.append(f'{n} × {pads.name.lower()}')
    if belt:
        n = int(balance // float(belt.price))
        if n:
            equivalents.append(f'{n} × {belt.name.lower()}')
    if equivalents:
        benefit = equivalents[0] if len(equivalents) == 1 else ', '.join(equivalents[:2])

    return render_template('coach/dashboard.html',
                           coach=coach,
                           orders=orders,
                           orders_count=orders_count,
                           total_earned=total_earned,
                           bonus_percent=int(TRAINER_BONUS * 100),
                           benefit=benefit)


@coach_bp.route('/qr')
@coach_required
def qr_code():
    coach = Coach.query.filter_by(user_id=current_user.id).first_or_404()

    img = qrcode.make(coach.referral_link)
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    buf.seek(0)

    return send_file(buf, mimetype='image/png')
