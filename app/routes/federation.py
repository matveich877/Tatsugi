from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.models import Federation, Club, Order, FederationBonusLog, Product, InviteCode
from functools import wraps
from decimal import Decimal, ROUND_HALF_UP
import uuid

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

    # Товарный эквивалент фонда. Бренд добавляет 50% при оформлении заказа.
    preferred_skus = ['TG-832824599903', 'TG-211681351153', 'TG-434254522733', 'TG-403547258263']
    products = Product.query.filter(Product.is_active, Product.sku.in_(preferred_skus)).all()
    products_by_sku = {product.sku: product for product in products}
    balance = Decimal(federation.bonus_balance or 0)
    fund_options = []
    for sku in preferred_skus:
        product = products_by_sku.get(sku)
        if product:
            price = Decimal(product.price)
            fund_options.append({
                'product': product,
                'quantity': int(balance // price),
                'with_match': int((balance * Decimal('1.5')) // price),
            })
    goal_quantity = 10
    goal_price = Decimal(fund_options[0]['product'].price) if fund_options else Decimal(0)
    goal_total = goal_price * goal_quantity
    goal_progress = min(100, int(balance / goal_total * 100)) if goal_total else 0

    return render_template('federation/dashboard.html',
                           federation=federation,
                           clubs_count=clubs_count,
                           orders_count=orders_count,
                           monthly_turnover=monthly_turnover,
                           progress=progress,
                           recent_bonuses=recent_bonuses,
                           fund_options=fund_options,
                           primary_fund=fund_options[0] if fund_options else None,
                           goal_quantity=goal_quantity,
                           goal_progress=goal_progress)


@federation_bp.route('/clubs')
@federation_required
def clubs():
    federation = Federation.query.filter_by(user_id=current_user.id).first_or_404()
    clubs_list = federation.clubs.all()
    invites = InviteCode.query.filter_by(federation_id=federation.id, type='club')        .order_by(InviteCode.created_at.desc()).all()
    return render_template('federation/clubs.html', federation=federation, clubs=clubs_list, invites=invites)


@federation_bp.route('/invite-club', methods=['POST'])
@federation_required
def invite_club():
    federation = Federation.query.filter_by(user_id=current_user.id).first_or_404()
    code = 'CLB' + uuid.uuid4().hex[:9].upper()
    while InviteCode.query.filter_by(code=code).first():
        code = 'CLB' + uuid.uuid4().hex[:9].upper()
    invite = InviteCode(code=code, federation_id=federation.id, type='club', max_uses=1)
    db.session.add(invite)
    db.session.commit()
    flash('Ссылка для клуба создана. Скопируйте её и отправьте председателю клуба.', 'success')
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
    products = Product.query.filter_by(is_active=True).order_by(Product.category, Product.price).all()
    selected_id = request.values.get('product_id', '')
    selected_product = next((p for p in products if p.id == selected_id), products[0] if products else None)

    def render_form(status=200):
        return render_template('federation/spend.html', federation=federation, products=products,
                               selected_product=selected_product), status

    if request.method == 'POST':
        try:
            quantity = int(request.form.get('qty', 1))
        except (TypeError, ValueError):
            quantity = 0
        size = request.form.get('size', '').strip()
        comment = request.form.get('comment', '').strip()
        if not selected_product or quantity < 1 or quantity > 20 or not size:
            flash('Выберите товар, размер и количество от 1 до 20', 'danger')
            return render_form(400)
        if selected_product.sizes and size not in selected_product.sizes:
            flash('Выбранный размер недоступен для этого товара', 'danger')
            return render_form(400)

        order_value = (Decimal(selected_product.price_for_size(size)) * quantity).quantize(Decimal('0.01'))
        federation_share = (order_value / Decimal('1.5')).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        brand_share = order_value - federation_share
        balance = Decimal(federation.bonus_balance or 0)
        if federation_share > balance:
            shortage = federation_share - balance
            flash(f'Для этого заказа не хватает {shortage:.2f} ₽ бонусов. Уменьшите количество или выберите другой товар.', 'danger')
            return render_form(400)

        description = f'{quantity} × {selected_product.name}, размер {size}'
        if comment:
            description += f' · {comment}'
        db.session.add(FederationBonusLog(
            federation_id=federation.id,
            amount=-federation_share,
            type='spend',
            comment=f'Заказ для сборной: {description}',
        ))
        db.session.add(FederationBonusLog(
            federation_id=federation.id,
            amount=brand_share,
            type='match',
            comment=f'Вклад Tatsugi в этот заказ: {brand_share:.2f} ₽',
        ))
        federation.bonus_balance = balance - federation_share
        db.session.commit()
        flash(f'Заказ на {order_value:.2f} ₽ оформлен: федерация использовала {federation_share:.2f} ₽ бонусов, Tatsugi добавил {brand_share:.2f} ₽.', 'success')
        return redirect(url_for('federation.dashboard'))

    return render_form()
