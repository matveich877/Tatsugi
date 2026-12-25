from flask import Blueprint, render_template, redirect, url_for, flash, request, session
from flask_login import login_user, current_user
from app.models import User

demo_bp = Blueprint('demo', __name__)


@demo_bp.route('/login/<role>')
def login_as(role):
    """Мгновенный вход как демо-пользователь."""
    session['interface_mode'] = 'demo'
    if current_user.is_authenticated:
        return redirect(_dashboard_url(current_user.role))

    phones = {
        'federation': '+79000000001',
        'club': '+79000000002',
        'coach': '+79000000003',
        'parent': '+79000000004',
    }

    phone = phones.get(role)
    if not phone:
        flash('Неизвестная роль', 'danger')
        return redirect(url_for('index'))

    user = User.query.filter_by(phone=phone).first()
    if not user:
        flash('Демо-пользователь не найден. Запустите seed_demo.py', 'danger')
        return redirect(url_for('index'))

    login_user(user, remember=True)
    flash(f'Вы вошли как {user.full_name} ({user.role})', 'success')
    return redirect(_dashboard_url(user.role))


def _dashboard_url(role):
    urls = {
        'federation': 'federation.dashboard',
        'club': 'club.dashboard',
        'coach': 'coach.dashboard',
        'parent': 'shop.index'
    }
    return url_for(urls.get(role, 'index'))