"""Report endpoints."""
from flask import jsonify

from database.connection import get_db
from services import relatorio_service


def relatorio_vendas():
    return jsonify({"dados": relatorio_service.relatorio_vendas(get_db()), "sucesso": True}), 200
