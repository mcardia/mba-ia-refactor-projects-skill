"""Order endpoints."""
from flask import jsonify

from controllers import validators
from database.connection import get_db
from middlewares.auth import eh_admin, usuario_atual
from models import pedido as pedido_model
from services import pedido_service
from utils.errors import ForbiddenError


def criar_pedido():
    usuario = usuario_atual()
    usuario_id, itens = validators.novo_pedido(validators.json_body())
    if usuario_id != usuario["id"] and not eh_admin(usuario):
        raise ForbiddenError("Pedido só pode ser criado para o próprio usuário")
    resultado = pedido_service.criar_pedido(get_db(), usuario_id, itens)
    return jsonify({"dados": resultado, "sucesso": True,
                    "mensagem": "Pedido criado com sucesso"}), 201


def listar_pedidos_usuario(usuario_id):
    return jsonify({"dados": pedido_model.listar(get_db(), usuario_id), "sucesso": True}), 200


def listar_todos_pedidos():
    return jsonify({"dados": pedido_model.listar(get_db()), "sucesso": True}), 200


def atualizar_status_pedido(pedido_id):
    novo_status = validators.status_pedido(validators.json_body())
    pedido_service.atualizar_status(get_db(), pedido_id, novo_status)
    return jsonify({"sucesso": True, "mensagem": "Status atualizado"}), 200
