"""Input validation shared by every controller. Validators raise domain errors (utils.errors)."""
import json
import math
import re
from datetime import datetime

from flask import request

from config.constants import DATE_FORMAT, MAX_DB_INTEGER
from utils.errors import UnsupportedMediaTypeError, ValidationError

INVALID_BODY = 'Dados inválidos'


def _reject_constant(name):
    raise ValueError(f'non-standard JSON constant {name}')


def _finite_float(raw):
    value = float(raw)
    if not math.isfinite(value):
        raise ValueError('non-finite number')
    return value


def json_body(allow_empty=False):
    """The request body as a JSON object (non-empty unless allow_empty);
    NaN/Infinity and invalid UTF-8 are refused."""
    if not request.is_json:
        raise UnsupportedMediaTypeError(INVALID_BODY)
    try:
        data = json.loads(request.get_data(cache=True).decode('utf-8'),
                          parse_constant=_reject_constant, parse_float=_finite_float)
    except (UnicodeDecodeError, ValueError, RecursionError):
        raise ValidationError(INVALID_BODY)
    if not isinstance(data, dict) or (not data and not allow_empty):
        raise ValidationError(INVALID_BODY)
    return data


def encodable(value, message):
    try:
        value.encode('utf-8')
    except UnicodeEncodeError:
        raise ValidationError(message)
    return value


def text(value, *, max_length, required_message, too_long_message, min_length=1,
         too_short_message=None, allow_blank=False):
    """A string within [min_length, max_length]; blank strings count as missing unless allowed."""
    if value is None or (isinstance(value, str) and not allow_blank and not value.strip()):
        raise ValidationError(required_message)
    if not isinstance(value, str):
        raise ValidationError(required_message)
    encodable(value, required_message)
    if len(value) < min_length:
        raise ValidationError(too_short_message or required_message)
    if len(value) > max_length:
        raise ValidationError(too_long_message)
    return value


def optional_text(value, *, max_length, message):
    """None or a string up to max_length."""
    if value is None:
        return None
    if not isinstance(value, str) or len(value) > max_length:
        raise ValidationError(message)
    return encodable(value, message)


def integer(value, *, minimum, maximum, message):
    """A JSON integer (integral floats such as 2.0 are accepted) within [minimum, maximum]."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValidationError(message)
    if isinstance(value, float):
        if not value.is_integer():
            raise ValidationError(message)
        value = int(value)
    if not minimum <= value <= maximum:
        raise ValidationError(message)
    return value


def query_integer(name, *, minimum=1, maximum=MAX_DB_INTEGER):
    """Optional integer query parameter; None when absent or empty."""
    raw = request.args.get(name, '')
    if raw == '':
        return None
    if not re.fullmatch(r'-?\d{1,19}', raw.strip()):
        raise ValidationError(f'Parâmetro inválido: {name}')
    value = int(raw)
    if not minimum <= value <= maximum:
        raise ValidationError(f'Parâmetro inválido: {name}')
    return value


def boolean(value, message):
    if not isinstance(value, bool):
        raise ValidationError(message)
    return value


def date(value, message):
    """'YYYY-MM-DD' string -> datetime."""
    if not isinstance(value, str):
        raise ValidationError(message)
    try:
        return datetime.strptime(value, DATE_FORMAT)
    except ValueError:
        raise ValidationError(message)


def choice(value, options, message):
    if not isinstance(value, str) or value not in options:
        raise ValidationError(message)
    return value


def matches(value, pattern, message, max_length):
    if not isinstance(value, str) or len(value) > max_length or not re.match(pattern, value):
        raise ValidationError(message)
    return encodable(value, message)
