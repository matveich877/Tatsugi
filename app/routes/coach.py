from flask import Blueprint, render_template, redirect, url_for, flash, request, send_file
from flask_login import login_required, current_user
from app import db
from app.models import Coach, Order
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
    total_earned = sum(float(o.total_amount) * 0.07 for o in orders if o.status == 'paid')

    return render_template('coach/dashboard.html',
                           coach=coach,
                           orders=orders,
                           orders_count=orders_count,
                           total_earned=total_earned)


@coach_bp.route('/qr')
@coach_required
def qr_code():
    coach = Coach.query.filter_by(user_id=current_user.id).first_or_404()

    img = qrcode.make(coach.referral_link)
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    buf.seek(0)

    return send_file(buf, mimetype='image/png')
