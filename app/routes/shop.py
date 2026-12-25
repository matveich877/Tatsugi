from flask import Blueprint, render_template, redirect, url_for, flash, request, session
from flask_login import login_required, current_user
from app import db
from app.models import Product, Order, Coach, Club, FederationBonusLog

shop_bp = Blueprint('shop', __name__)


def _purchase_context():
    """Определяет участников заказа по текущей роли пользователя."""
    coach = None
    club = None
    automatic = False
    if current_user.role == 'coach':
        coach = Coach.query.filter_by(user_id=current_user.id).first_or_404()
        club = coach.club
        automatic = True
    elif current_user.role == 'club':
        club = Club.query.filter_by(user_id=current_user.id).first_or_404()
        automatic = True
    return {
        'coach': coach,
        'club': club,
        'federation': club.federation if club else None,
        'automatic': automatic,
        'discount_percent': float(club.discount_percent) if club else 10.0,
    }


@shop_bp.route('/')
def index():
    products = Product.query.filter_by(is_active=True).order_by(Product.category, Product.price).all()
    return render_template('shop/index.html', products=products)


@shop_bp.route('/product/<product_id>')
def product_detail(product_id):
    product = db.session.get(Product, product_id)
    if not product or not product.is_active:
        return render_template('404.html'), 404
    return render_template('shop/product.html', product=product)


@shop_bp.route('/order', methods=['GET', 'POST'])
@login_required
def create_order():
    products = Product.query.filter_by(is_active=True).order_by(Product.category, Product.price).all()
    selected_id = request.values.get('product_id', '')
    selected_product = next((p for p in products if p.id == selected_id), products[0] if products else None)
    context = _purchase_context()
    default_code = context['coach'].referral_code if context['coach'] else ('COACH001' if current_user.role == 'parent' else '')
    referral_code = request.values.get('referral_code', default_code).strip().upper()

    if request.method == 'POST':
        if not selected_product:
            flash('Каталог пока пуст', 'danger')
            return redirect(url_for('shop.index'))
        try:
            qty = int(request.form.get('qty', 1))
        except (TypeError, ValueError):
            qty = 0
        size = request.form.get('size', '').strip()
        if qty < 1 or qty > 20:
            flash('Количество должно быть от 1 до 20', 'danger')
            return render_template('shop/order.html', products=products, selected_product=selected_product,
                                   referral_code=referral_code, order_context=context), 400
        if not size or size not in (selected_product.sizes or []):
            flash('Выберите доступный размер', 'danger')
            return render_template('shop/order.html', products=products, selected_product=selected_product,
                                   referral_code=referral_code, order_context=context), 400

        coach = context['coach']
        club = context['club']
        if not context['automatic']:
            coach = Coach.query.filter_by(referral_code=referral_code).first() if referral_code else None
            if referral_code and not coach:
                flash('Код тренера не найден. Проверьте код или оставьте поле пустым.', 'danger')
                return render_template('shop/order.html', products=products, selected_product=selected_product,
                                       referral_code=referral_code, order_context=context), 400
            club = coach.club if coach else None

        federation = club.federation if club else None
        unit_price = float(selected_product.price_for_size(size))
        unit_discount = unit_price * float(club.discount_percent) / 100 if club else 0
        total = round((unit_price - unit_discount) * qty, 2)

        order = Order(
            coach_id=coach.id if coach else None,
            club_id=club.id if club else None,
            federation_id=federation.id if federation else None,
            items=[{
                'product_id': selected_product.id,
                'name': selected_product.name,
                'qty': qty,
                'price': unit_price,
                'size': size,
            }],
            total_amount=total,
            discount_amount=round(unit_discount * qty, 2),
            status='paid',
        )
        db.session.add(order)
        db.session.flush()

        if federation:
            bonus = round(total * 0.05, 2)
            federation.bonus_balance = float(federation.bonus_balance or 0) + bonus
            federation.annual_turnover = float(federation.annual_turnover or 0) + total
            buyer_names = {'club': 'клуба', 'coach': 'тренера', 'parent': 'родителя'}
            buyer = buyer_names.get(current_user.role, 'участника')
            db.session.add(FederationBonusLog(
                federation_id=federation.id,
                order_id=order.id,
                amount=bonus,
                type='accrual',
                comment=f'5% с заказа {buyer} #{order.id[:8]}',
            ))
        if coach:
            coach.referral_balance = float(coach.referral_balance or 0) + round(total * 0.07, 2)

        db.session.commit()
        is_demo = session.get('interface_mode', 'demo') == 'demo'
        if is_demo:
            flash('Демо-заказ оформлен. Бонусы начислены.' if federation else 'Демо-заказ оформлен.', 'success')
        else:
            flash('Заказ оформлен. Скидка и начисления сохранены.' if federation else 'Заказ оформлен.', 'success')
        return redirect(url_for('shop.order_success', order_id=order.id))

    return render_template('shop/order.html', products=products, selected_product=selected_product,
                           referral_code=referral_code, order_context=context)


@shop_bp.route('/order/<order_id>')
@login_required
def order_success(order_id):
    order = db.session.get(Order, order_id)
    if not order:
        return render_template('404.html'), 404
    total = float(order.total_amount)
    rewards = {
        'federation': round(total * 0.05, 2) if order.federation_id else 0,
        'coach': round(total * 0.07, 2) if order.coach_id else 0,
        'discount': float(order.discount_amount or 0),
        'federation_balance': float(order.federation.bonus_balance) if order.federation else 0,
        'coach_balance': float(order.coach.referral_balance) if order.coach else 0,
    }
    primary_product = Product.query.filter_by(sku='TG-832824599903', is_active=True).first()
    federation_equipment = {
        'name': primary_product.name,
        'quantity': int(float(order.federation.bonus_balance or 0) // float(primary_product.price)),
    } if order.federation and primary_product else None
    return render_template('shop/order_success.html', order=order, rewards=rewards,
                           federation_equipment=federation_equipment)


@shop_bp.route('/t/<referral_code>')
def referral_link(referral_code):
    coach = Coach.query.filter_by(referral_code=referral_code.upper()).first_or_404()
    products = Product.query.filter_by(is_active=True).all()
    return render_template('shop/referral.html', coach=coach, products=products)
