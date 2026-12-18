from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.models import Product, Order, Athlete, Coach, Club, Federation, FederationBonusLog

shop_bp = Blueprint('shop', __name__)


@shop_bp.route('/')
def index():
    products = Product.query.filter_by(is_active=True).all()
    return render_template('shop/index.html', products=products)


@shop_bp.route('/product/<product_id>')
def product_detail(product_id):
    product = Product.query.get_or_404(product_id)
    return render_template('shop/product.html', product=product)


@shop_bp.route('/order', methods=['GET', 'POST'])
@login_required
def create_order():
    if request.method == 'POST':
        product_id = request.form.get('product_id')
        size = request.form.get('size')
        qty = int(request.form.get('qty', 1))
        referral_code = request.form.get('referral_code', '')

        product = Product.query.get_or_404(product_id)

        # Поиск тренера по реферальному коду
        coach = None
        if referral_code:
            coach = Coach.query.filter_by(referral_code=referral_code).first()

        # Определение клуба и федерации
        club = None
        federation = None
        if coach:
            club = coach.club
            federation = club.federation

        # Расчёт скидки
        discount = 0
        if club:
            discount = float(product.price) * float(club.discount_percent) / 100

        total = float(product.price) * qty - discount * qty

        # Создание заказа
        order = Order(
            coach_id=coach.id if coach else None,
            club_id=club.id if club else None,
            federation_id=federation.id if federation else None,
            items=[{
                'product_id': product.id,
                'name': product.name,
                'qty': qty,
                'price': float(product.price),
                'size': size
            }],
            total_amount=total,
            discount_amount=discount * qty,
            status='paid'  # Имитация оплаты
        )
        db.session.add(order)

        # Начисление бонусов федерации (5%)
        if federation:
            bonus = total * 0.05
            federation.bonus_balance += bonus
            federation.annual_turnover += total

            log = FederationBonusLog(
                federation_id=federation.id,
                order_id=order.id,
                amount=bonus,
                type='accrual',
                comment=f'Заказ #{order.id[:8]}'
            )
            db.session.add(log)

        # Начисление тренеру (7%)
        if coach:
            coach.referral_balance += total * 0.07

        db.session.commit()

        flash(f'Заказ оформлен! Сумма: {total:.0f} ₽', 'success')
        return redirect(url_for('shop.order_success', order_id=order.id))

    products = Product.query.filter_by(is_active=True).all()
    return render_template('shop/order.html', products=products)


@shop_bp.route('/order/<order_id>')
@login_required
def order_success(order_id):
    order = Order.query.get_or_404(order_id)
    return render_template('shop/order_success.html', order=order)


@shop_bp.route('/t/<referral_code>')
def referral_link(referral_code):
    """Реферальная ссылка тренера."""
    coach = Coach.query.filter_by(referral_code=referral_code).first_or_404()
    products = Product.query.filter_by(is_active=True).all()
    return render_template('shop/referral.html', coach=coach, products=products)
