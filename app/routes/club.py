from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.models import Club, Athlete, Coach, Order, InviteCode
from functools import wraps
import csv
import io
import uuid

club_bp = Blueprint('club', __name__)


def club_required(f):
    @wraps(f)
    @login_required
    def decorated(*args, **kwargs):
        if current_user.role != 'club':
            flash('Доступ только для клубов', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated


@club_bp.route('/')
@club_bp.route('/dashboard')
@club_required
def dashboard():
    club = Club.query.filter_by(user_id=current_user.id).first_or_404()

    athletes = club.athletes.all()
    coaches = club.coaches.all()
    orders = Order.query.filter_by(club_id=club.id).order_by(Order.created_at.desc()).limit(10).all()

    return render_template('club/dashboard.html',
                           club=club,
                           athletes=athletes,
                           coaches=coaches,
                           orders=orders,
                           athletes_count=len(athletes),
                           orders_count=Order.query.filter_by(club_id=club.id).count())


@club_bp.route('/settings', methods=['GET', 'POST'])
@club_required
def settings():
    club = Club.query.filter_by(user_id=current_user.id).first_or_404()
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        if len(name) < 2 or len(name) > 255:
            flash('Название клуба должно содержать от 2 до 255 символов', 'danger')
            return render_template('club/settings.html', club=club), 400
        club.name = name
        db.session.commit()
        flash('Название клуба обновлено', 'success')
        return redirect(url_for('club.dashboard'))
    return render_template('club/settings.html', club=club)


@club_bp.route('/athletes')
@club_required
def athletes():
    club = Club.query.filter_by(user_id=current_user.id).first_or_404()
    athletes_list = club.athletes.all()
    return render_template('club/athletes.html', club=club, athletes=athletes_list)


@club_bp.route('/athletes/add', methods=['GET', 'POST'])
@club_required
def add_athlete():
    club = Club.query.filter_by(user_id=current_user.id).first_or_404()

    if request.method == 'POST':
        athlete = Athlete(
            club_id=club.id,
            full_name=request.form.get('full_name'),
            birth_year=int(request.form.get('birth_year') or 0) or None,
            height_cm=int(request.form.get('height_cm') or 0) or None,
            weight_kg=int(request.form.get('weight_kg') or 0) or None,
            gi_size=request.form.get('gi_size'),
            belt_color=request.form.get('belt_color'),
            parent_phone=request.form.get('parent_phone')
        )
        db.session.add(athlete)
        db.session.commit()
        flash('Спортсмен добавлен', 'success')
        return redirect(url_for('club.athletes'))

    return render_template('club/add_athlete.html', club=club)


@club_bp.route('/athletes/import', methods=['GET', 'POST'])
@club_required
def import_athletes():
    club = Club.query.filter_by(user_id=current_user.id).first_or_404()

    if request.method == 'POST':
        if 'file' not in request.files:
            flash('Файл не загружен', 'danger')
            return redirect(request.url)

        file = request.files['file']
        if file.filename == '':
            flash('Файл не выбран', 'danger')
            return redirect(request.url)

        if file and file.filename.endswith('.csv'):
            try:
                stream = io.StringIO(file.stream.read().decode('utf-8-sig'))
                reader = csv.DictReader(stream)

                count = 0
                for row in reader:
                    athlete = Athlete(
                        club_id=club.id,
                        full_name=row.get('ФИО', '').strip(),
                        birth_year=int(row.get('Год рождения', 0) or 0) or None,
                        height_cm=int(row.get('Рост', 0) or 0) or None,
                        weight_kg=int(row.get('Вес', 0) or 0) or None,
                        gi_size=row.get('Размер', '').strip() or None,
                        belt_color=row.get('Пояс', '').strip() or None,
                        parent_phone=row.get('Телефон родителя', '').strip() or None
                    )
                    db.session.add(athlete)
                    count += 1

                db.session.commit()
                flash(f'Импортировано {count} спортсменов', 'success')
                return redirect(url_for('club.athletes'))

            except Exception as e:
                flash(f'Ошибка импорта: {str(e)}', 'danger')

    return render_template('club/import_athletes.html', club=club)


@club_bp.route('/coaches')
@club_required
def coaches():
    club = Club.query.filter_by(user_id=current_user.id).first_or_404()
    coaches_list = club.coaches.all()
    invites = InviteCode.query.filter_by(club_id=club.id, type='coach')        .order_by(InviteCode.created_at.desc()).all()
    return render_template('club/coaches.html', club=club, coaches=coaches_list, invites=invites)


@club_bp.route('/coaches/invite', methods=['POST'])
@club_required
def invite_coach():
    club = Club.query.filter_by(user_id=current_user.id).first_or_404()
    code = 'TRN' + uuid.uuid4().hex[:9].upper()
    while InviteCode.query.filter_by(code=code).first():
        code = 'TRN' + uuid.uuid4().hex[:9].upper()
    invite = InviteCode(code=code, club_id=club.id, type='coach', max_uses=1)
    db.session.add(invite)
    db.session.commit()
    flash('Ссылка для тренера создана. Скопируйте её и отправьте тренеру.', 'success')
    return redirect(url_for('club.coaches'))
