from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from app import db
from app.models import User

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(_dashboard_url(current_user.role))

    if request.method == 'POST':
        phone = request.form.get('phone', '').strip()
        password = request.form.get('password', '')
        remember = bool(request.form.get('remember'))

        user = User.query.filter_by(phone=phone).first()

        if user and check_password_hash(user.password_hash, password):
            login_user(user, remember=remember)
            next_page = request.args.get('next')
            if next_page:
                return redirect(next_page)
            return redirect(_dashboard_url(user.role))
        else:
            flash('Неверный телефон или пароль', 'danger')

    return render_template('auth/login.html')


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        phone = request.form.get('phone', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        role = request.form.get('role', 'parent')
        full_name = request.form.get('full_name', '').strip()

        if User.query.filter_by(phone=phone).first():
            flash('Пользователь с таким телефоном уже существует', 'danger')
            return render_template('auth/register.html')

        user = User(
            phone=phone,
            email=email,
            password_hash=generate_password_hash(password),
            role=role,
            full_name=full_name
        )
        db.session.add(user)
        db.session.commit()

        flash('Регистрация успешна. Войдите.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('auth/register.html')


@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Вы вышли из системы', 'info')
    return redirect(url_for('index'))


def _dashboard_url(role):
    urls = {
        'federation': 'federation.dashboard',
        'club': 'club.dashboard',
        'coach': 'coach.dashboard',
        'parent': 'shop.index'
    }
    return url_for(urls.get(role, 'index'))
