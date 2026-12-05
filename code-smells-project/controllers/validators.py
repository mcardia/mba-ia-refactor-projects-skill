"""Input validation shared by the controllers. Every failure raises ValidationError (400)."""
import json
import math
import re

from flask import request

from config.constants import (CATEGORIA_PADRAO, CATEGORIAS_VALIDAS, DESCRICAO_MAX, EMAIL_MAX,
                              ESTOQUE_MAX, ITENS_POR_PEDIDO_MAX, NOME_PRODUTO_MAX,
                              NOME_PRODUTO_MIN, NOME_USUARIO_MAX, PRECO_MAX, QUANTIDADE_MAX,
                              SENHA_MAX, SQLITE_INT_MAX, STATUS_PEDIDO_VALIDOS)
from utils.errors import ValidationError

DADOS_INVALIDOS = "Dados inválidos"
MAX_TEXTO_FILTRO = float("inf")
EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _rejeitar_constante(nome):
    raise ValueError("non-standard JSON constant " + nome)


def _float_finito(texto):
    valor = float(texto)
    if not math.isfinite(valor):
        raise ValueError("non-finite number")
    return valor


def json_body():
    """The request body as a JSON object; NaN/Infinity/overflowing numbers are refused."""
    bruto = request.get_data(cache=True)
    try:
        dados = json.loads(bruto.decode("utf-8"), parse_constant=_rejeitar_constante,
                           parse_float=_float_finito)
    except (ValueError, RecursionError) as err:
        raise ValidationError(DADOS_INVALIDOS) from err
    if not isinstance(dados, dict) or not dados:
        raise ValidationError(DADOS_INVALIDOS)
    return dados


def _eh_numero(valor):
    return isinstance(valor, (int, float)) and not isinstance(valor, bool) and math.isfinite(valor)


def _codificavel(valor):
    try:
        valor.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def texto(valor, mensagem, maximo, minimo=1):
    if not isinstance(valor, str) or not _codificavel(valor):
        raise ValidationError(mensagem)
    if len(valor.strip()) < minimo or len(valor) > maximo:
        raise ValidationError(mensagem)
    return valor


def inteiro_positivo(valor, mensagem, maximo=SQLITE_INT_MAX):
    if isinstance(valor, float) and _eh_numero(valor) and valor.is_integer():
        valor = int(valor)
    if not isinstance(valor, int) or isinstance(valor, bool) or not 0 < valor <= maximo:
        raise ValidationError(mensagem)
    return valor


def produto(dados):
    for campo, mensagem in (("nome", "Nome é obrigatório"), ("preco", "Preço é obrigatório"),
                            ("estoque", "Estoque é obrigatório")):
        if campo not in dados or dados[campo] is None:
            raise ValidationError(mensagem)
    nome, preco, estoque = dados["nome"], dados["preco"], dados["estoque"]
    descricao = dados.get("descricao")
    descricao = "" if descricao is None else descricao
    categoria = dados.get("categoria")
    categoria = CATEGORIA_PADRAO if categoria is None else categoria

    if not _eh_numero(preco):
        raise ValidationError("Preço deve ser um número")
    if isinstance(estoque, float) and _eh_numero(estoque) and estoque.is_integer():
        estoque = int(estoque)
    if not isinstance(estoque, int) or isinstance(estoque, bool):
        raise ValidationError("Estoque deve ser um número inteiro")
    if preco < 0:
        raise ValidationError("Preço não pode ser negativo")
    if estoque < 0:
        raise ValidationError("Estoque não pode ser negativo")
    if preco > PRECO_MAX or estoque > ESTOQUE_MAX:
        raise ValidationError("Preço ou estoque acima do limite")
    if not isinstance(nome, str) or not _codificavel(nome):
        raise ValidationError("Nome inválido")
    if len(nome.strip()) < NOME_PRODUTO_MIN:
        raise ValidationError("Nome muito curto")
    if len(nome) > NOME_PRODUTO_MAX:
        raise ValidationError("Nome muito longo")
    texto(descricao, "Descrição inválida", DESCRICAO_MAX, minimo=0)
    if categoria not in CATEGORIAS_VALIDAS:
        raise ValidationError("Categoria inválida. Válidas: " + str(CATEGORIAS_VALIDAS))
    return {"nome": nome, "descricao": descricao, "preco": preco, "estoque": estoque,
            "categoria": categoria}


def _parametro_preco(nome):
    valor = request.args.get(nome)
    if valor is None or valor == "":
        return None
    try:
        numero = _float_finito(valor)
    except ValueError as err:
        raise ValidationError(nome + " inválido") from err
    return numero


def filtros_busca():
    termo = request.args.get("q", "")
    categoria = request.args.get("categoria") or None
    # Filters are never stored: any text the original accepted keeps working.
    texto(termo, "Termo de busca inválido", MAX_TEXTO_FILTRO, minimo=0)
    if categoria is not None:
        texto(categoria, "Categoria inválida", MAX_TEXTO_FILTRO)
    return {"termo": termo, "categoria": categoria, "preco_min": _parametro_preco("preco_min"),
            "preco_max": _parametro_preco("preco_max")}


def novo_usuario(dados):
    nome, email, senha = dados.get("nome"), dados.get("email"), dados.get("senha")
    if not nome or not email or not senha:
        raise ValidationError("Nome, email e senha são obrigatórios")
    texto(nome, "Nome inválido", NOME_USUARIO_MAX)
    texto(email, "Email inválido", EMAIL_MAX)
    if not EMAIL_REGEX.match(email):
        raise ValidationError("Email inválido")
    texto(senha, "Senha inválida", SENHA_MAX, minimo=0)
    return {"nome": nome, "email": email, "senha": senha}


def credenciais(dados):
    email, senha = dados.get("email"), dados.get("senha")
    if not email or not senha:
        raise ValidationError("Email e senha são obrigatórios")
    texto(email, "Email ou senha inválidos", EMAIL_MAX)
    texto(senha, "Email ou senha inválidos", SENHA_MAX, minimo=0)
    return email, senha


def novo_pedido(dados):
    usuario_id = dados.get("usuario_id")
    itens = dados.get("itens", [])
    if not usuario_id:
        raise ValidationError("Usuario ID é obrigatório")
    usuario_id = inteiro_positivo(usuario_id, "Usuario ID inválido")
    if not itens:
        raise ValidationError("Pedido deve ter pelo menos 1 item")
    if not isinstance(itens, list) or len(itens) > ITENS_POR_PEDIDO_MAX:
        raise ValidationError("Itens inválidos")
    mensagem = "Item inválido: produto_id e quantidade devem ser inteiros positivos"
    validados = []
    for item in itens:
        if not isinstance(item, dict):
            raise ValidationError(mensagem)
        validados.append((inteiro_positivo(item.get("produto_id"), mensagem),
                          inteiro_positivo(item.get("quantidade"), mensagem, QUANTIDADE_MAX)))
    return usuario_id, validados


def status_pedido(dados):
    novo_status = dados.get("status", "")
    if not isinstance(novo_status, str) or novo_status not in STATUS_PEDIDO_VALIDOS:
        raise ValidationError("Status inválido")
    return novo_status
