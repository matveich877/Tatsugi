from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.models import Federation, Club, Order, FederationBonusLog
from functools import wraps

federation_bp = Blueprint('federation', __name__)


def federation_required(f):
    @wraps(f)
    @login_required
    def decorated(*args, **kwargs):
        if current_user.role != 'federation':
            flash('Доступ только для федераций', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated


@federation_bp.route('/')
@federation_bp.route('/dashboard')
@federation_required
def dashboard():
    federation = Federation.query.filter_by(user_id=current_user.id).first_or_404()

    # Статистика
    clubs_count = federation.clubs.count()
    orders = Order.query.filter_by(federation_id=federation.id).all()
    orders_count = len(orders)
    monthly_turnover = sum(float(o.total_amount) for o in orders if o.status == 'paid')

    # Прогресс к следующему статусу
    next_target = federation.next_status_target
    progress = None
    if next_target:
        progress = min(100, int(float(federation.annual_turnover) / next_target * 100))

    # Последние бонусы
    recent_bonuses = FederationBonusLog.query.filter_by(federation_id=federation.id)        .order_by(FederationBonusLog.created_at.desc()).limit(5).all()

    return render_template('federation/dashboard.html',
                           federation=federation,
                           clubs_count=clubs_count,
                           orders_count=orders_count,
                           monthly_turnover=monthly_turnover,
                           progress=progress,
                           recent_bonuses=recent_bonuses)


@federation_bp.route('/clubs')
@federation_required
def clubs():
    federation = Federation.query.filter_by(user_id=current_user.id).first_or_404()
    clubs_list = federation.clubs.all()
    return render_template('federation/clubs.html', federation=federation, clubs=clubs_list)


@federation_bp.route('/invite-club', methods=['POST'])
@federation_required
def invite_club():
    federation = Federation.query.filter_by(user_id=current_user.id).first_or_404()
    # В реальности: генерация уникальной ссылки и отправка
    flash('Ссылка-приглашение для клуба создана. Отправьте её председателю клуба.', 'success')
    return redirect(url_for('federation.clubs'))


@federation_bp.route('/bonus-log')
@federation_required
def bonus_log():
    federation = Federation.query.filter_by(user_id=current_user.id).first_or_404()
    logs = FederationBonusLog.query.filter_by(federation_id=federation.id)        .order_by(FederationBonusLog.created_at.desc()).all()
    return render_template('federation/bonus_log.html', federation=federation, logs=logs)


@federation_bp.route('/spend', methods=['GET', 'POST'])
@federation_required
def spend():
    federation = Federation.query.filter_by(user_id=current_user.id).first_or_404()

    if request.method == 'POST':
        amount = float(request.form.get('amount', 0))
        comment = request.form.get('comment', '')

        if amount <= 0:
            flash('Введите корректную сумму', 'danger')
        elif amount > float(federation.bonus_balance):
            flash('Недостаточно бонусов', 'danger')
        else:
            # Списание
            log = FederationBonusLog(
                federation_id=federation.id,
                amount=-amount,
                type='spend',
                comment=comment or 'Заказ экипировки для сборной'
            )
            federation.bonus_balance -= amount

            # Матчинг бренда 50%
            match_amount = amount * 0.5
            match_log = FederationBonusLog(
                federation_id=federation.id,
                amount=match_amount,
                type='match',
                comment='Матчинг бренда +50%'
            )
            federation.bonus_balance += match_amount

            db.session.add(log)
            db.session.add(match_log)
            db.session.commit()

            flash(f'Заказ оформлен. Списано {amount:.0f} ₽, матчинг бренда +{match_amount:.0f} ₽', 'success')
            return redirect(url_for('federation.dashboard'))

    return render_template('federation/spend.html', federation=federation)
