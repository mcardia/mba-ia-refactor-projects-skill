"""Session guard: signed, expiring Bearer token issued at login. The account and its role are
always reloaded from the database; the token is bound to the stored password hash."""
import hashlib
import hmac
from functools import wraps

from flask import current_app, g, request
from itsdangerous import BadSignature, URLSafeTimedSerializer

from config.constants import SQLITE_INT_MAX, TIPO_ADMIN
from database.connection import get_db
from models import usuario as usuario_model
from utils.errors import ForbiddenError, UnauthorizedError

TOKEN_INVALIDO = "Token inválido ou expirado"


def _signer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="login")


def _versao_credencial(registro):
    """Changes with the password and differs per account (ids reused after a reset)."""
    material = f'{registro["id"]}:{registro["senha"]}'.encode()
    return hashlib.sha256(material).hexdigest()[:16]


def emitir_token(registro):
    return _signer().dumps({"uid": registro["id"], "v": _versao_credencial(registro)})


def usuario_atual():
    if "usuario" in g:
        return g.usuario
    cabecalho = request.headers.get("Authorization", "")
    if not cabecalho.startswith("Bearer "):
        raise UnauthorizedError("Token de autenticação obrigatório")
    try:
        claims = _signer().loads(cabecalho[len("Bearer "):],
                                 max_age=current_app.config["TOKEN_MAX_AGE_SECONDS"])
    except BadSignature as err:  # SignatureExpired is a subclass
        raise UnauthorizedError(TOKEN_INVALIDO) from err
    uid = claims.get("uid") if isinstance(claims, dict) else None
    if not isinstance(uid, int) or isinstance(uid, bool) or not 0 < uid <= SQLITE_INT_MAX:
        raise UnauthorizedError(TOKEN_INVALIDO)
    registro = usuario_model.buscar_registro(get_db(), uid)
    if registro is None or not hmac.compare_digest(str(claims.get("v", "")),
                                                   _versao_credencial(registro)):
        raise UnauthorizedError(TOKEN_INVALIDO)
    g.usuario = usuario_model.to_dict(registro)
    return g.usuario


def eh_admin(usuario):
    return usuario["tipo"] == TIPO_ADMIN


def require_session(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        usuario_atual()
        return view(*args, **kwargs)
    return wrapper


def require_admin(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not eh_admin(usuario_atual()):
            raise ForbiddenError("Acesso restrito a administradores")
        return view(*args, **kwargs)
    return wrapper


def require_self_or_admin(param):
    """Account data: the account's own session, or the admin role."""
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            usuario = usuario_atual()
            if usuario["id"] != kwargs[param] and not eh_admin(usuario):
                raise ForbiddenError("Acesso negado aos dados de outro usuário")
            return view(*args, **kwargs)
        return wrapper
    return decorator
