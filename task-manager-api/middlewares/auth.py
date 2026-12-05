"""Session guard for the existing login: signed, expiring bearer tokens bound to the account."""
import hmac
from functools import wraps

from flask import current_app, g, request
from itsdangerous import BadSignature, URLSafeTimedSerializer

from config.constants import PRIVILEGED_ROLE
from models.user import User
from utils.errors import ForbiddenError, UnauthorizedError

TOKEN_REQUIRED = 'Token de autenticação obrigatório'
TOKEN_INVALID = 'Token inválido ou expirado'
FORBIDDEN = 'Acesso negado'


def _signer():
    return URLSafeTimedSerializer(current_app.config['SECRET_KEY'], salt='auth-token')


def issue_token(user):
    return _signer().dumps({'uid': user.id, 'v': user.credential_version()})


def current_user():
    """The authenticated account (cached per request). Role and active flag come from the DB."""
    if 'current_user' in g:
        return g.current_user
    header = request.headers.get('Authorization', '')
    if not header.startswith('Bearer ') or not header[len('Bearer '):].strip():
        raise UnauthorizedError(TOKEN_REQUIRED)
    try:
        claims = _signer().loads(header[len('Bearer '):].strip(),
                                 max_age=current_app.config['TOKEN_MAX_AGE_SECONDS'])
    except BadSignature:  # includes SignatureExpired
        raise UnauthorizedError(TOKEN_INVALID)
    if not isinstance(claims, dict):
        raise UnauthorizedError(TOKEN_INVALID)
    user = User.get_by_id(claims.get('uid'))  # None for a deleted account or a malformed id
    if user is None or not user.active:
        raise UnauthorizedError(TOKEN_INVALID)
    if not hmac.compare_digest(str(claims.get('v', '')), user.credential_version()):
        raise UnauthorizedError(TOKEN_INVALID)  # password changed or id reused by a new account
    g.current_user = user
    return user


def optional_user():
    """The authenticated account when an Authorization header is sent, else None."""
    if not request.headers.get('Authorization'):
        return None
    return current_user()


def require_session(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        current_user()
        return view(*args, **kwargs)
    return wrapper


def require_admin(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if current_user().role != PRIVILEGED_ROLE:
            raise ForbiddenError(FORBIDDEN)
        return view(*args, **kwargs)
    return wrapper


def require_self_or_admin(param='user_id'):
    """Access to a user account: the account's own session, or the privileged role."""
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            user = current_user()
            if user.id != kwargs[param] and user.role != PRIVILEGED_ROLE:
                raise ForbiddenError(FORBIDDEN)
            return view(*args, **kwargs)
        return wrapper
    return decorator
