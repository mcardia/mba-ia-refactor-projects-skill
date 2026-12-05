"""Report and statistics use cases."""
from models.user import User
from services import report_service
from utils.errors import NotFoundError


def task_stats():
    return report_service.task_stats()


def summary():
    return report_service.summary()


def user_report(user_id):
    user = User.get_by_id(user_id)
    if user is None:
        raise NotFoundError('Usuário não encontrado')
    return report_service.user_report(user)
