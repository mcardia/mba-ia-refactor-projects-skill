"""User and login use cases."""
import logging

from config.constants import (DEFAULT_ROLE, EMAIL_MAX_LENGTH, EMAIL_PATTERN, PASSWORD_MAX_LENGTH,
                              PASSWORD_MIN_LENGTH, ROLES, USER_NAME_MAX_LENGTH)
from controllers import validators
from middlewares.auth import current_user, issue_token, optional_user
from models.task import Task
from models.user import User
from utils.errors import (ConflictError, ForbiddenError, NotFoundError, UnauthorizedError,
                          ValidationError)

logger = logging.getLogger(__name__)

USER_NOT_FOUND = 'Usuário não encontrado'
INVALID_CREDENTIALS = 'Credenciais inválidas'
ADMIN_ONLY_FIELDS = ('role', 'active')


def _get_or_404(user_id):
    user = User.get_by_id(user_id)
    if user is None:
        raise NotFoundError(USER_NOT_FOUND)
    return user


def _name(value):
    return validators.text(value, max_length=USER_NAME_MAX_LENGTH,
                           required_message='Nome é obrigatório',
                           too_long_message='Nome muito longo', allow_blank=True)


def _email(value):
    return validators.matches(value, EMAIL_PATTERN, 'Email inválido', EMAIL_MAX_LENGTH)


def _password(value, too_short_message):
    if not isinstance(value, str):
        raise ValidationError('Senha inválida')
    validators.text(value, min_length=PASSWORD_MIN_LENGTH, max_length=PASSWORD_MAX_LENGTH,
                    required_message='Senha é obrigatória', too_short_message=too_short_message,
                    too_long_message='Senha muito longa', allow_blank=True)
    return value


def _role(value):
    return validators.choice(value, ROLES, 'Role inválido')


def _ensure_email_free(email, owner_id=None):
    existing = User.get_by_email(email)
    if existing is not None and existing.id != owner_id:
        raise ConflictError('Email já cadastrado')


# ---- use cases ------------------------------------------------------------------------------
def list_users():
    """[(user, task_count)] with one grouped count query."""
    totals = Task.totals_by_user()
    return [(user, totals.get(user.id, (0, 0))[0]) for user in User.list_all()]


def get_user(user_id):
    user = _get_or_404(user_id)
    return user, Task.list_by_user(user_id)


def list_user_tasks(user_id):
    _get_or_404(user_id)
    return Task.list_by_user(user_id)


def create_user():
    data = validators.json_body()
    if not data.get('name'):
        raise ValidationError('Nome é obrigatório')
    if not data.get('email'):
        raise ValidationError('Email é obrigatório')
    if not data.get('password'):
        raise ValidationError('Senha é obrigatória')
    name = _name(data['name'])
    email = _email(data['email'])
    password = _password(data['password'],
                         f'Senha deve ter no mínimo {PASSWORD_MIN_LENGTH} caracteres')
    _ensure_email_free(email)
    role = _role(data.get('role', DEFAULT_ROLE))
    if role != DEFAULT_ROLE:
        requester = optional_user()
        if requester is None:
            raise UnauthorizedError('Token de autenticação obrigatório')
        if not requester.is_admin():
            raise ForbiddenError('Apenas administradores podem definir este role')

    user = User(name=name, email=email, role=role)
    user.set_password(password)
    user.save()
    logger.info('User created: id=%s', user.id)
    return user


def update_user(user_id):
    """The route already ensured: own session or admin. Access fields need the admin role."""
    user = _get_or_404(user_id)
    data = validators.json_body()
    if any(field in data for field in ADMIN_ONLY_FIELDS) and not current_user().is_admin():
        raise ForbiddenError('Apenas administradores podem alterar role ou active')

    if 'name' in data:
        user.name = _name(data['name'])
    if 'email' in data:
        email = _email(data['email'])
        _ensure_email_free(email, owner_id=user_id)
        user.email = email
    if 'password' in data:
        user.set_password(_password(data['password'], 'Senha muito curta'))
    if 'role' in data:
        user.role = _role(data['role'])
    if 'active' in data:
        user.active = validators.boolean(data['active'], 'Valor inválido para active')
    user.save()
    logger.info('User updated: id=%s', user.id)
    return user


def delete_user(user_id):
    user = _get_or_404(user_id)
    user.delete_with_tasks()
    logger.info('User deleted: id=%s', user_id)


def login():
    data = validators.json_body()
    email, password = data.get('email'), data.get('password')
    if not email or not password or not isinstance(email, str) or not isinstance(password, str):
        raise ValidationError('Email e senha são obrigatórios')
    for value in (email, password):
        validators.encodable(value, 'Email e senha são obrigatórios')

    user = User.get_by_email(email)
    if user is None or not user.check_password(password):
        raise UnauthorizedError(INVALID_CREDENTIALS)
    if not user.active:
        raise ForbiddenError('Usuário inativo')
    user.save()  # persists a legacy hash upgraded by check_password (no-op otherwise)
    return user, issue_token(user)
