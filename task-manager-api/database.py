from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event
from sqlalchemy.engine import Engine

from config.constants import MAX_DB_INTEGER

db = SQLAlchemy()


@event.listens_for(Engine, 'connect')
def _enable_sqlite_foreign_keys(dbapi_connection, _record):
    """SQLite ignores declared foreign keys unless this pragma is on for each connection."""
    if dbapi_connection.__class__.__module__.startswith('sqlite3'):
        cursor = dbapi_connection.cursor()
        cursor.execute('PRAGMA foreign_keys=ON')
        cursor.close()


def commit():
    """Commit the unit of work; roll everything back if any statement fails."""
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise


class PersistenceMixin:
    @classmethod
    def get_by_id(cls, ident):
        if isinstance(ident, bool) or not isinstance(ident, int) or not 1 <= ident <= MAX_DB_INTEGER:
            return None
        return db.session.get(cls, ident)

    def save(self):
        db.session.add(self)
        commit()
        return self

    def delete(self):
        db.session.delete(self)
        commit()
