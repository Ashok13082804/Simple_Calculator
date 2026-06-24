"""Database models for Smart Calculator"""

from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin

db = SQLAlchemy()


class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime)
    preferred_theme = db.Column(db.String(10), default='dark')
    avatar_color = db.Column(db.String(7), default='#6c63ff')

    calculations = db.relationship('Calculation', backref='user', lazy='dynamic',
                                   cascade='all, delete-orphan')
    favorites = db.relationship('Favorite', backref='user', lazy='dynamic',
                                cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'created_at': self.created_at.isoformat(),
            'preferred_theme': self.preferred_theme,
            'avatar_color': self.avatar_color
        }


class Calculation(db.Model):
    __tablename__ = 'calculations'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    expression = db.Column(db.Text, nullable=False)
    result = db.Column(db.Text)
    mode = db.Column(db.String(50), default='basic')
    steps = db.Column(db.Text)  # JSON string
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    is_favorite = db.Column(db.Boolean, default=False)

    def to_dict(self):
        import json
        return {
            'id': self.id,
            'expression': self.expression,
            'result': self.result,
            'mode': self.mode,
            'steps': json.loads(self.steps) if self.steps else [],
            'created_at': self.created_at.isoformat(),
            'is_favorite': self.is_favorite
        }


class Favorite(db.Model):
    __tablename__ = 'favorites'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    name = db.Column(db.String(200), nullable=False)
    expression = db.Column(db.Text, nullable=False)
    result = db.Column(db.Text)
    tags = db.Column(db.String(500))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'expression': self.expression,
            'result': self.result,
            'tags': self.tags.split(',') if self.tags else [],
            'created_at': self.created_at.isoformat()
        }
