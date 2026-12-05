from config.constants import DEFAULT_COLOR
from database import PersistenceMixin, commit, db
from models.task import Task
from utils.time import utc_now


class Category(PersistenceMixin, db.Model):
    __tablename__ = 'categories'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(300), nullable=True)
    color = db.Column(db.String(7), default=DEFAULT_COLOR)
    created_at = db.Column(db.DateTime, default=utc_now)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'color': self.color,
            'created_at': str(self.created_at),
        }

    @classmethod
    def list_all(cls):
        return cls.query.order_by(cls.id).all()

    @classmethod
    def count_all(cls):
        return cls.query.count()

    def delete_detaching_tasks(self):
        """Delete the category and clear it from its tasks in one transaction."""
        Task.detach_category(self.id)
        db.session.delete(self)
        commit()
