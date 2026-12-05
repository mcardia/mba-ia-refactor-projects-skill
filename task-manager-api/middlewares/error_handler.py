"""Centralized error handling: every error leaves in the project's envelope {'error': <message>}."""
import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

from utils.errors import AppError

logger = logging.getLogger(__name__)

_HTTP_MESSAGES = {
    400: 'Dados inválidos',
    401: 'Não autenticado',
    403: 'Acesso negado',
    404: 'Recurso não encontrado',
    405: 'Método não permitido',
    413: 'Requisição muito grande',
    415: 'Dados inválidos',
}
INTERNAL_ERROR = 'Erro interno'


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(err):
        return jsonify({'error': err.message}), err.status

    @app.errorhandler(HTTPException)
    def handle_http_error(err):
        message = _HTTP_MESSAGES.get(err.code, err.name)
        response = jsonify({'error': message})
        if err.code == 405 and err.valid_methods:
            response.headers['Allow'] = ', '.join(err.valid_methods)
        return response, err.code

    @app.errorhandler(Exception)
    def handle_unexpected(err):
        logger.exception('Unhandled error')
        return jsonify({'error': INTERNAL_ERROR}), 500
