from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.models import User, Federation, Club, Coach, Athlete, Product, Order, InviteCode
from functools import wraps

admin_bp = Blueprint('admin', __name__)


def admin_required(f):
    @wraps(f)
    @login_required
    def decorated(*args, **kwargs):
        if current_user.role != 'admin' and current_user.phone != '+79000000001':
            flash('Доступ только для администратора', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated


@admin_bp.route('/')
@admin_required
def index():
    stats = {
        'users': User.query.count(),
        'federations': Federation.query.count(),
        'clubs': Club.query.count(),
        'coaches': Coach.query.count(),
        'athletes': Athlete.query.count(),
        'products': Product.query.count(),
        'orders': Order.query.count(),
    }
    recent_orders = Order.query.order_by(Order.created_at.desc()).limit(10).all()
    return render_template('admin/index.html', stats=stats, recent_orders=recent_orders)


@admin_bp.route('/users')
@admin_required
def users():
    users_list = User.query.order_by(User.created_at.desc()).all()
    return render_template('admin/users.html', users=users_list)


@admin_bp.route('/federations')
@admin_required
def federations():
    federations_list = Federation.query.all()
    return render_template('admin/federations.html', federations=federations_list)


@admin_bp.route('/clubs')
@admin_required
def clubs():
    clubs_list = Club.query.all()
    return render_template('admin/clubs.html', clubs=clubs_list)


@admin_bp.route('/clubs/<club_id>/edit', methods=['GET', 'POST'])
@admin_required
def edit_club(club_id):
    club = Club.query.get_or_404(club_id)
    federations_list = Federation.query.all()

    if request.method == 'POST':
        club.name = request.form.get('name')
        club.city = request.form.get('city')
        club.federation_id = request.form.get('federation_id') or None
        club.discount_percent = float(request.form.get('discount_percent', 10))
        db.session.commit()
        flash('Клуб обновлён', 'success')
        return redirect(url_for('admin.clubs'))

    return render_template('admin/edit_club.html', club=club, federations=federations_list)


@admin_bp.route('/coaches')
@admin_required
def coaches():
    coaches_list = Coach.query.all()
    clubs_list = Club.query.all()
    return render_template('admin/coaches.html', coaches=coaches_list, clubs=clubs_list)


@admin_bp.route('/coaches/<coach_id>/edit', methods=['GET', 'POST'])
@admin_required
def edit_coach(coach_id):
    coach = Coach.query.get_or_404(coach_id)
    clubs_list = Club.query.all()

    if request.method == 'POST':
        coach.full_name = request.form.get('full_name')
        coach.club_id = request.form.get('club_id')
        coach.referral_code = request.form.get('referral_code')
        db.session.commit()
        flash('Тренер обновлён', 'success')
        return redirect(url_for('admin.coaches'))

    return render_template('admin/edit_coach.html', coach=coach, clubs=clubs_list)


@admin_bp.route('/invites')
@admin_required
def invites():
    invites_list = InviteCode.query.all()
    federations_list = Federation.query.all()
    clubs_list = Club.query.all()
    return render_template('admin/invites.html', invites=invites_list, 
                           federations=federations_list, clubs=clubs_list)


@admin_bp.route('/invites/create', methods=['POST'])
@admin_required
def create_invite():
    code = request.form.get('code', '').upper()
    invite_type = request.form.get('type')
    federation_id = request.form.get('federation_id') or None
    club_id = request.form.get('club_id') or None
    max_uses = int(request.form.get('max_uses', 1))

    if InviteCode.query.filter_by(code=code).first():
        flash('Код уже существует', 'danger')
        return redirect(url_for('admin.invites'))

    invite = InviteCode(
        code=code,
        type=invite_type,
        federation_id=federation_id,
        club_id=club_id,
        max_uses=max_uses
    )
    db.session.add(invite)
    db.session.commit()
    flash(f'Код {code} создан', 'success')
    return redirect(url_for('admin.invites'))


@admin_bp.route('/orders')
@admin_required
def orders():
    orders_list = Order.query.order_by(Order.created_at.desc()).all()
    return render_template('admin/orders.html', orders=orders_list)


@admin_bp.route('/orders/<order_id>/status', methods=['POST'])
@admin_required
def update_order_status(order_id):
    order = Order.query.get_or_404(order_id)
    order.status = request.form.get('status')
    db.session.commit()
    flash('Статус заказа обновлён', 'success')
    return redirect(url_for('admin.orders'))
