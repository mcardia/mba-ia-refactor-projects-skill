"""Product endpoints: read input, validate, call the model, choose the status code."""
import logging

from flask import jsonify

from controllers import validators
from database.connection import get_db
from models import produto as produto_model
from utils.errors import NotFoundError

logger = logging.getLogger(__name__)

PRODUTO_NAO_ENCONTRADO = "Produto não encontrado"


def listar_produtos():
    produtos = produto_model.listar(get_db())
    logger.info("Listando %d produtos", len(produtos))
    return jsonify({"dados": produtos, "sucesso": True}), 200


def buscar_produto(produto_id):
    produto = produto_model.buscar_por_id(get_db(), produto_id)
    if produto is None:
        raise NotFoundError(PRODUTO_NAO_ENCONTRADO)
    return jsonify({"dados": produto, "sucesso": True}), 200


def buscar_produtos():
    filtros = validators.filtros_busca()
    resultados = produto_model.pesquisar(get_db(), **filtros)
    return jsonify({"dados": resultados, "total": len(resultados), "sucesso": True}), 200


def criar_produto():
    campos = validators.produto(validators.json_body())
    produto_id = produto_model.criar(get_db(), **campos)
    logger.info("Produto criado com ID: %s", produto_id)
    return jsonify({"dados": {"id": produto_id}, "sucesso": True, "mensagem": "Produto criado"}), 201


def atualizar_produto(produto_id):
    conn = get_db()
    if produto_model.buscar_por_id(conn, produto_id) is None:
        raise NotFoundError(PRODUTO_NAO_ENCONTRADO)
    campos = validators.produto(validators.json_body())
    if not produto_model.atualizar(conn, produto_id, **campos):
        raise NotFoundError(PRODUTO_NAO_ENCONTRADO)
    return jsonify({"sucesso": True, "mensagem": "Produto atualizado"}), 200


def deletar_produto(produto_id):
    if not produto_model.deletar(get_db(), produto_id):
        raise NotFoundError(PRODUTO_NAO_ENCONTRADO)
    logger.info("Produto %s deletado", produto_id)
    return jsonify({"sucesso": True, "mensagem": "Produto deletado"}), 200
