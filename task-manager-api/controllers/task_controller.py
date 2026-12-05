"""Task use cases: read input, validate, call the model, return domain objects."""
import logging

from config.constants import (DEFAULT_PRIORITY, DESCRIPTION_MAX_LENGTH, MAX_DB_INTEGER,
                              PRIORITY_MAX, PRIORITY_MIN, STATUS_PENDING, TAGS_MAX_LENGTH,
                              TASK_STATUSES, TITLE_MAX_LENGTH, TITLE_MIN_LENGTH)
from controllers import validators
from flask import request
from models.category import Category
from models.task import Task
from models.user import User
from utils.errors import NotFoundError, ValidationError
from utils.time import utc_now

logger = logging.getLogger(__name__)

TASK_NOT_FOUND = 'Task não encontrada'
USER_NOT_FOUND = 'Usuário não encontrado'
CATEGORY_NOT_FOUND = 'Categoria não encontrada'


def _get_or_404(task_id):
    task = Task.get_by_id(task_id)
    if task is None:
        raise NotFoundError(TASK_NOT_FOUND)
    return task


def _title(value):
    return validators.text(value, min_length=TITLE_MIN_LENGTH, max_length=TITLE_MAX_LENGTH,
                           required_message='Título é obrigatório',
                           too_short_message='Título muito curto',
                           too_long_message='Título muito longo', allow_blank=True)


def _reference(value, model, field, not_found_message):
    """None detaches; anything else must be the integer id of an existing record."""
    if value is None:
        return None
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError(f'{field} inválido')
    if model.get_by_id(value) is None:  # also None for ids outside the storable range
        raise NotFoundError(not_found_message)
    return value


def _due_date(value, message):
    if not value:  # missing, null or empty clears the due date (original behavior)
        return None
    return validators.date(value, message)


def _tags(value):
    if not value:
        return None
    if isinstance(value, list):
        if not all(isinstance(tag, str) for tag in value):
            raise ValidationError('Tags inválidas')
        value = ','.join(value)
    return validators.optional_text(value, max_length=TAGS_MAX_LENGTH, message='Tags inválidas')


def _priority(value):
    return validators.integer(value, minimum=PRIORITY_MIN, maximum=PRIORITY_MAX,
                              message='Prioridade deve ser entre 1 e 5')


def _status(value):
    return validators.choice(value, TASK_STATUSES, 'Status inválido')


def _description(value):
    return validators.optional_text(value, max_length=DESCRIPTION_MAX_LENGTH,
                                    message='Descrição inválida')


# ---- use cases ------------------------------------------------------------------------------
def list_tasks():
    return Task.list_with_relations()


def get_task(task_id):
    return _get_or_404(task_id)


def search_tasks():
    return Task.search(
        text=request.args.get('q', ''),
        status=request.args.get('status', ''),
        priority=validators.query_integer('priority', minimum=-MAX_DB_INTEGER),
        user_id=validators.query_integer('user_id', minimum=-MAX_DB_INTEGER),
    )


def create_task():
    data = validators.json_body()
    if not data.get('title'):
        raise ValidationError('Título é obrigatório')
    fields = {
        'title': _title(data.get('title')),
        'description': _description(data.get('description', '')),
        'status': _status(data.get('status', STATUS_PENDING)),
        'priority': _priority(data.get('priority', DEFAULT_PRIORITY)),
        'user_id': _reference(data.get('user_id'), User, 'user_id', USER_NOT_FOUND),
        'category_id': _reference(data.get('category_id'), Category, 'category_id',
                                  CATEGORY_NOT_FOUND),
        'due_date': _due_date(data.get('due_date'), 'Formato de data inválido. Use YYYY-MM-DD'),
        'tags': _tags(data.get('tags')),
    }
    task = Task(**fields).save()
    logger.info('Task created: id=%s', task.id)
    return task


def update_task(task_id):
    task = _get_or_404(task_id)
    data = validators.json_body()
    parsers = {
        'title': _title,
        'description': _description,
        'status': _status,
        'priority': _priority,
        'user_id': lambda value: _reference(value, User, 'user_id', USER_NOT_FOUND),
        'category_id': lambda value: _reference(value, Category, 'category_id',
                                                CATEGORY_NOT_FOUND),
        'due_date': lambda value: _due_date(value, 'Formato de data inválido'),
        'tags': _tags,
    }
    changes = {field: parse(data[field]) for field, parse in parsers.items() if field in data}
    for field, value in changes.items():
        setattr(task, field, value)
    task.updated_at = utc_now()
    task.save()
    logger.info('Task updated: id=%s', task.id)
    return task


def delete_task(task_id):
    task = _get_or_404(task_id)
    task.delete()
    logger.info('Task deleted: id=%s', task_id)
