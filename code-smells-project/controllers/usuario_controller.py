"""User and login endpoints."""
import logging

from flask import jsonify

from controllers import validators
from database.connection import get_db
from middlewares.auth import emitir_token
from models import usuario as usuario_model
from utils.errors import NotFoundError, UnauthorizedError

logger = logging.getLogger(__name__)


def listar_usuarios():
    return jsonify({"dados": usuario_model.listar(get_db()), "sucesso": True}), 200


def buscar_usuario(usuario_id):
    usuario = usuario_model.buscar_por_id(get_db(), usuario_id)
    if usuario is None:
        raise NotFoundError("Usuário não encontrado")
    return jsonify({"dados": usuario, "sucesso": True}), 200


def criar_usuario():
    campos = validators.novo_usuario(validators.json_body())
    usuario_id = usuario_model.criar(get_db(), **campos)  # always the default role
    logger.info("Usuário criado: id %s", usuario_id)
    return jsonify({"dados": {"id": usuario_id}, "sucesso": True}), 201


def login():
    email, senha = validators.credenciais(validators.json_body())
    registro = usuario_model.autenticar(get_db(), email, senha)
    if registro is None:
        logger.info("Login falhou")
        raise UnauthorizedError("Email ou senha inválidos")
    logger.info("Login bem-sucedido: id %s", registro["id"])
    dados = usuario_model.to_dict(registro, usuario_model.CAMPOS_LOGIN)
    dados["token"] = emitir_token(registro)
    return jsonify({"dados": dados, "sucesso": True, "mensagem": "Login OK"}), 200
