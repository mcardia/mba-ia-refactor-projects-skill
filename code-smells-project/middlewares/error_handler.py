"""Single error handler: every failure leaves as {"erro": <mensagem>, "sucesso": false}."""
import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

from utils.errors import AppError

logger = logging.getLogger(__name__)

MENSAGENS_HTTP = {
    400: "Requisição inválida",
    404: "Recurso não encontrado",
    405: "Método não permitido",
    413: "Requisição muito grande",
    415: "Dados inválidos",
}


def _erro(mensagem, status):
    return jsonify({"erro": mensagem, "sucesso": False}), status


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(err):
        return _erro(err.mensagem, err.status)

    @app.errorhandler(HTTPException)
    def handle_http_error(err):
        response = _erro(MENSAGENS_HTTP.get(err.code, err.name), err.code)
        if err.code == 405 and err.valid_methods:
            response[0].headers["Allow"] = ", ".join(err.valid_methods)
        return response

    @app.errorhandler(Exception)
    def handle_unexpected(err):
        logger.exception("Erro inesperado")
        return _erro("Erro interno do servidor", 500)
