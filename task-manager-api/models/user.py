import hashlib
import hmac
import re

from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from config.constants import DEFAULT_ROLE, PRIVILEGED_ROLE
from database import PersistenceMixin, commit, db
from models.task import Task
from utils.errors import ConflictError
from utils.time import utc_now

_LEGACY_MD5 = re.compile(r'^[0-9a-f]{32}$')


class User(PersistenceMixin, db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), default=DEFAULT_ROLE)
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=utc_now)

    def to_dict(self):
        """Public representation: the password hash is never serialized."""
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'role': self.role,
            'active': self.active,
            'created_at': str(self.created_at),
        }

    # ---- credentials --------------------------------------------------------------------
    def set_password(self, raw_password):
        self.password = generate_password_hash(raw_password)

    def check_password(self, raw_password):
        """Verify a password; a legacy unsalted MD5 hash is upgraded in place when it matches
        (the caller persists it with save())."""
        stored = self.password or ''
        if _LEGACY_MD5.match(stored):
            candidate = hashlib.md5(raw_password.encode()).hexdigest()
            if not hmac.compare_digest(candidate, stored):
                return False
            self.set_password(raw_password)
            return True
        try:
            return check_password_hash(stored, raw_password)
        except ValueError:
            return False

    def credential_version(self):
        """Changes whenever the password changes and differs between accounts."""
        return hashlib.sha256((self.password or '').encode()).hexdigest()[:16]

    def is_admin(self):
        return self.role == PRIVILEGED_ROLE

    # ---- persistence --------------------------------------------------------------------
    def save(self):
        db.session.add(self)
        try:
            commit()
        except IntegrityError:
            raise ConflictError('Email já cadastrado')
        return self

    def delete_with_tasks(self):
        """Delete the user and every task assigned to it in one transaction."""
        Task.delete_by_user(self.id)
        db.session.delete(self)
        commit()

    @classmethod
    def get_by_email(cls, email):
        return cls.query.filter_by(email=email).first()

    @classmethod
    def list_all(cls):
        return cls.query.order_by(cls.id).all()

    @classmethod
    def count_all(cls):
        return cls.query.count()
