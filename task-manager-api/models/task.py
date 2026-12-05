from sqlalchemy import case, func
from sqlalchemy.orm import joinedload

from config.constants import (CLOSED_STATUSES, DEFAULT_PRIORITY, STATUS_DONE, STATUS_PENDING,
                              TASK_STATUSES)
from database import PersistenceMixin, db
from utils.time import utc_now


class Task(PersistenceMixin, db.Model):
    __tablename__ = 'tasks'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(50), default=STATUS_PENDING)
    priority = db.Column(db.Integer, default=DEFAULT_PRIORITY)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=utc_now)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now)
    due_date = db.Column(db.DateTime, nullable=True)
    tags = db.Column(db.String(500), nullable=True)

    user = db.relationship('User', backref='tasks')
    category = db.relationship('Category', backref='tasks')

    # ---- entity rules -------------------------------------------------------------------
    def is_overdue(self, now=None):
        now = now or utc_now()
        return bool(self.due_date and self.due_date < now and self.status not in CLOSED_STATUSES)

    def tag_list(self):
        return self.tags.split(',') if self.tags else []

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'status': self.status,
            'priority': self.priority,
            'user_id': self.user_id,
            'category_id': self.category_id,
            'created_at': str(self.created_at),
            'updated_at': str(self.updated_at),
            'due_date': str(self.due_date) if self.due_date else None,
            'tags': self.tag_list(),
        }

    # ---- queries ------------------------------------------------------------------------
    @classmethod
    def list_with_relations(cls):
        return (cls.query.options(joinedload(cls.user), joinedload(cls.category))
                .order_by(cls.id).all())

    @classmethod
    def list_by_user(cls, user_id):
        return cls.query.filter_by(user_id=user_id).order_by(cls.id).all()

    @classmethod
    def search(cls, text=None, status=None, priority=None, user_id=None):
        query = cls.query
        if text:
            pattern = f'%{text}%'
            query = query.filter(db.or_(cls.title.like(pattern), cls.description.like(pattern)))
        if status:
            query = query.filter(cls.status == status)
        if priority is not None:
            query = query.filter(cls.priority == priority)
        if user_id is not None:
            query = query.filter(cls.user_id == user_id)
        return query.order_by(cls.id).all()

    @classmethod
    def count_all(cls):
        return cls.query.count()

    @classmethod
    def count_by_status(cls):
        rows = db.session.query(cls.status, func.count(cls.id)).group_by(cls.status).all()
        counts = dict(rows)
        return {status: counts.get(status, 0) for status in TASK_STATUSES}

    @classmethod
    def count_by_priority(cls):
        return dict(db.session.query(cls.priority, func.count(cls.id)).group_by(cls.priority).all())

    @classmethod
    def count_by_category(cls):
        return dict(db.session.query(cls.category_id, func.count(cls.id))
                    .group_by(cls.category_id).all())

    @classmethod
    def totals_by_user(cls):
        """{user_id: (total, done)} in one grouped query."""
        rows = (db.session.query(cls.user_id, func.count(cls.id),
                                 func.sum(case((cls.status == STATUS_DONE, 1), else_=0)))
                .group_by(cls.user_id).all())
        return {user_id: (total, int(done or 0)) for user_id, total, done in rows}

    @classmethod
    def list_overdue(cls, now):
        return (cls.query.filter(cls.due_date.isnot(None), cls.due_date < now,
                                 cls.status.notin_(CLOSED_STATUSES))
                .order_by(cls.id).all())

    @classmethod
    def count_created_since(cls, moment):
        return cls.query.filter(cls.created_at >= moment).count()

    @classmethod
    def count_done_since(cls, moment):
        return cls.query.filter(cls.status == STATUS_DONE, cls.updated_at >= moment).count()

    @classmethod
    def detach_category(cls, category_id):
        """Clear the reference to a category that is about to be deleted (same transaction)."""
        cls.query.filter_by(category_id=category_id).update({'category_id': None})

    @classmethod
    def delete_by_user(cls, user_id):
        cls.query.filter_by(user_id=user_id).delete()
