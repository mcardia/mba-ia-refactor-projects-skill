"""Index, health check and admin maintenance endpoints."""
import logging

from flask import current_app, jsonify

from config.constants import API_VERSION, SQL_MAX
from controllers import validators
from database.connection import get_db
from models import sistema as sistema_model
from utils.errors import ForbiddenError, ValidationError

logger = logging.getLogger(__name__)


def index():
    return jsonify({
        "mensagem": "Bem-vindo à API da Loja",
        "versao": API_VERSION,
        "endpoints": {
            "produtos": "/produtos",
            "usuarios": "/usuarios",
            "pedidos": "/pedidos",
            "login": "/login",
            "relatorios": "/relatorios/vendas",
            "health": "/health",
        },
    })


def health_check():
    return jsonify({
        "status": "ok",
        "database": "connected",
        "counts": sistema_model.contagens(get_db()),
        "versao": API_VERSION,
        "ambiente": current_app.config["ENVIRONMENT"],
    }), 200


def reset_database():
    sistema_model.resetar(get_db())
    logger.warning("Banco de dados resetado")
    return jsonify({"mensagem": "Banco de dados resetado", "sucesso": True}), 200


def executar_query():
    if not current_app.config["ADMIN_SQL_ENABLED"]:
        raise ForbiddenError("Endpoint desabilitado (defina ADMIN_SQL_ENABLED=1)")
    dados = validators.json_body()
    sql = dados.get("sql", "")
    if not sql:
        raise ValidationError("Query não informada")
    validators.texto(sql, "Query inválida", SQL_MAX)
    resultado = sistema_model.consultar_somente_leitura(current_app.config["DATABASE_PATH"], sql)
    return jsonify({"dados": resultado, "sucesso": True}), 200
