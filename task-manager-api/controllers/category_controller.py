"""Category use cases."""
import logging

from config.constants import (CATEGORY_DESCRIPTION_MAX_LENGTH, CATEGORY_NAME_MAX_LENGTH,
                              COLOR_MAX_LENGTH, DEFAULT_COLOR)
from controllers import validators
from models.category import Category
from models.task import Task
from utils.errors import NotFoundError, ValidationError

logger = logging.getLogger(__name__)

CATEGORY_NOT_FOUND = 'Categoria não encontrada'


def _get_or_404(category_id):
    category = Category.get_by_id(category_id)
    if category is None:
        raise NotFoundError(CATEGORY_NOT_FOUND)
    return category


def _name(value):
    return validators.text(value, max_length=CATEGORY_NAME_MAX_LENGTH,
                           required_message='Nome é obrigatório',
                           too_long_message='Nome muito longo', allow_blank=True)


def _description(value):
    return validators.optional_text(value, max_length=CATEGORY_DESCRIPTION_MAX_LENGTH,
                                    message='Descrição muito longa')


def _color(value):
    return validators.optional_text(value, max_length=COLOR_MAX_LENGTH, message='Cor inválida')


def list_categories():
    """[(category, task_count)] with one grouped count query."""
    counts = Task.count_by_category()
    return [(category, counts.get(category.id, 0)) for category in Category.list_all()]


def create_category():
    data = validators.json_body()
    if not data.get('name'):
        raise ValidationError('Nome é obrigatório')
    category = Category(
        name=_name(data['name']),
        description=_description(data.get('description', '')),
        color=_color(data.get('color', DEFAULT_COLOR)),
    ).save()
    logger.info('Category created: id=%s', category.id)
    return category


def update_category(category_id):
    category = _get_or_404(category_id)
    data = validators.json_body(allow_empty=True)  # the original answered {} with 200
    if 'name' in data:
        category.name = _name(data['name'])
    if 'description' in data:
        category.description = _description(data['description'])
    if 'color' in data:
        category.color = _color(data['color'])
    return category.save()


def delete_category(category_id):
    category = _get_or_404(category_id)
    category.delete_detaching_tasks()
    logger.info('Category deleted: id=%s', category_id)
