import uuid
import hmac
from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from app import db
from app.models import User, Federation, Club, Coach, InviteCode

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(_dashboard_url(current_user.role))

    if request.method == 'POST':
        phone = request.form.get('phone', '').strip()
        password = request.form.get('password', '')
        user = User.query.filter_by(phone=phone).first()
        if user and check_password_hash(user.password_hash, password):
            login_user(user, remember=bool(request.form.get('remember')))
            next_page = request.args.get('next', '')
            if next_page.startswith('/') and not next_page.startswith('//'):
                return redirect(next_page)
            return redirect(_dashboard_url(user.role))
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
        organization_name = request.form.get('organization_name', '').strip()
        city = request.form.get('city', '').strip()
        invite_code = request.form.get('invite_code', '').strip().upper()

        if role not in {'parent', 'club', 'coach', 'federation'} or not full_name or len(password) < 6:
            flash('Проверьте роль, ФИО и пароль (минимум 6 символов)', 'danger')
            return render_template('auth/register.html'), 400
        if User.query.filter_by(phone=phone).first():
            flash('Пользователь с таким телефоном уже существует', 'danger')
            return render_template('auth/register.html'), 400
        if role in {'club', 'federation'} and not organization_name:
            flash('Укажите название клуба или федерации', 'danger')
            return render_template('auth/register.html'), 400

        invite = None
        if role == 'federation':
            expected_code = current_app.config['FEDERATION_REGISTRATION_CODE']
            if not invite_code or not hmac.compare_digest(invite_code, expected_code):
                flash('Для регистрации федерации нужен действующий код Tatsugi', 'danger')
                return render_template('auth/register.html'), 400
        elif invite_code:
            expected_type = 'coach' if role == 'coach' else 'club'
            invite = InviteCode.query.filter_by(code=invite_code, type=expected_type, is_active=True).first()
            if not invite or invite.used_count >= invite.max_uses:
                flash('Пригласительный код не найден или уже использован', 'danger')
                return render_template('auth/register.html'), 400
        if role == 'coach' and not invite:
            flash('Для регистрации тренера нужен код клуба. Для демо: COACH2024', 'danger')
            return render_template('auth/register.html'), 400

        try:
            user = User(phone=phone, email=email, password_hash=generate_password_hash(password),
                        role=role, full_name=full_name)
            db.session.add(user)
            db.session.flush()

            if role == 'federation':
                db.session.add(Federation(user_id=user.id, name=organization_name, region=city))
            elif role == 'club':
                db.session.add(Club(
                    user_id=user.id,
                    federation_id=invite.federation_id if invite else None,
                    name=organization_name,
                    city=city,
                    invite_code='CLUB' + uuid.uuid4().hex[:6].upper(),
                    discount_percent=10.0,
                ))
            elif role == 'coach':
                db.session.add(Coach(
                    user_id=user.id,
                    club_id=invite.club_id,
                    full_name=full_name,
                    referral_code='C' + uuid.uuid4().hex[:8].upper(),
                ))
            if invite:
                invite.used_count += 1

            db.session.commit()
            login_user(user)
            flash('Аккаунт и кабинет созданы', 'success')
            return redirect(_dashboard_url(role))
        except Exception:
            db.session.rollback()
            raise

    invite_code = request.args.get('invite', '').strip().upper()
    invited_role = None
    invite_error = None
    if invite_code:
        invite = InviteCode.query.filter_by(code=invite_code, is_active=True).first()
        if invite and invite.used_count < invite.max_uses:
            invited_role = invite.type
        else:
            invite_error = 'Эта ссылка-приглашение недействительна или уже использована. Запросите новую ссылку у клуба или федерации.'

    return render_template('auth/register.html', invite_code=invite_code,
                           invited_role=invited_role, invite_error=invite_error)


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
        'parent': 'shop.index',
    }
    return url_for(urls.get(role, 'index'))
