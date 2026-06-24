"""Authentication Blueprint - Login, Signup, Logout"""

import re
from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, session
from flask_login import login_user, logout_user, login_required, current_user
from flask_bcrypt import Bcrypt
from backend.database import db, User

auth_bp = Blueprint('auth', __name__)
bcrypt = Bcrypt()

EMAIL_RE = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
USERNAME_RE = re.compile(r'^[a-zA-Z0-9_]{3,30}$')


def init_bcrypt(app):
    bcrypt.init_app(app)


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        data = request.get_json(silent=True) or request.form
        identifier = str(data.get('identifier', '')).strip()[:120]
        password = str(data.get('password', ''))[:200]

        if not identifier or not password:
            msg = 'Username/email and password are required.'
            if request.is_json:
                return jsonify({'success': False, 'error': msg}), 400
            flash(msg, 'error')
            return redirect(url_for('auth.login'))

        # Find user by username or email
        user = User.query.filter(
            (User.username == identifier) | (User.email == identifier)
        ).first()

        if user and bcrypt.check_password_hash(user.password_hash, password):
            login_user(user, remember=True)
            user.last_login = datetime.utcnow()
            db.session.commit()
            if request.is_json:
                return jsonify({'success': True, 'redirect': url_for('dashboard')})
            return redirect(url_for('dashboard'))
        else:
            msg = 'Invalid credentials. Please try again.'
            if request.is_json:
                return jsonify({'success': False, 'error': msg}), 401
            flash(msg, 'error')

    return render_template('login.html')


@auth_bp.route('/signup', methods=['POST'])
def signup():
    data = request.get_json(silent=True) or request.form
    username = str(data.get('username', '')).strip()
    email = str(data.get('email', '')).strip().lower()
    password = str(data.get('password', ''))
    confirm = str(data.get('confirm_password', ''))

    # Validation
    errors = []
    if not USERNAME_RE.match(username):
        errors.append('Username must be 3-30 alphanumeric characters or underscores.')
    if not EMAIL_RE.match(email):
        errors.append('Please enter a valid email address.')
    if len(password) < 8:
        errors.append('Password must be at least 8 characters.')
    if password != confirm:
        errors.append('Passwords do not match.')
    if User.query.filter_by(username=username).first():
        errors.append('Username already taken.')
    if User.query.filter_by(email=email).first():
        errors.append('Email already registered.')

    if errors:
        if request.is_json:
            return jsonify({'success': False, 'errors': errors}), 400
        for e in errors:
            flash(e, 'error')
        return redirect(url_for('auth.login'))

    # Create user
    pw_hash = bcrypt.generate_password_hash(password).decode('utf-8')
    user = User(username=username, email=email, password_hash=pw_hash)
    db.session.add(user)
    db.session.commit()

    login_user(user, remember=True)
    if request.is_json:
        return jsonify({'success': True, 'redirect': url_for('dashboard')})
    return redirect(url_for('dashboard'))


@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    session.clear()
    return redirect(url_for('landing'))


@auth_bp.route('/profile', methods=['GET', 'PUT'])
@login_required
def profile():
    if request.method == 'PUT':
        data = request.get_json()
        if 'preferred_theme' in data:
            current_user.preferred_theme = data['preferred_theme']
        if 'avatar_color' in data:
            color = str(data['avatar_color'])
            if re.match(r'^#[0-9a-fA-F]{6}$', color):
                current_user.avatar_color = color
        db.session.commit()
        return jsonify({'success': True, 'user': current_user.to_dict()})
    return jsonify({'user': current_user.to_dict()})
