"""Order use cases: creation (stock + items, atomic) and status transitions."""
from config.constants import STATUS_APROVADO, STATUS_CANCELADO
from database.connection import transaction
from models import pedido as pedido_model
from models import produto as produto_model
from models import usuario as usuario_model
from services import notification_service
from utils.errors import ConflictError, NotFoundError, ValidationError


def criar_pedido(conn, usuario_id, itens):
    """itens: list of (produto_id, quantidade), already validated."""
    with transaction(conn):
        if not usuario_model.existe(conn, usuario_id):
            raise ValidationError("Usuário " + str(usuario_id) + " não encontrado")
        produtos = produto_model.buscar_por_ids(conn, [produto_id for produto_id, _ in itens])
        for produto_id, _ in itens:
            if produto_id not in produtos:
                raise ValidationError("Produto " + str(produto_id) + " não encontrado")
        precos = {produto_id: produto["preco"] for produto_id, produto in produtos.items()}
        pedido_id, total = pedido_model.inserir(conn, usuario_id, itens, precos)
    notification_service.pedido_criado(pedido_id, usuario_id)
    return {"pedido_id": pedido_id, "total": total}


def atualizar_status(conn, pedido_id, novo_status):
    with transaction(conn):
        status_atual = pedido_model.buscar_status(conn, pedido_id)
        if status_atual is None:
            raise NotFoundError("Pedido não encontrado")
        if status_atual == STATUS_CANCELADO and novo_status != STATUS_CANCELADO:
            raise ConflictError("Pedido cancelado não pode mudar de status")
        if novo_status == STATUS_CANCELADO and status_atual != STATUS_CANCELADO:
            pedido_model.devolver_estoque(conn, pedido_id)
        pedido_model.atualizar_status(conn, pedido_id, novo_status)
    if novo_status == STATUS_APROVADO:
        notification_service.pedido_aprovado(pedido_id)
    if novo_status == STATUS_CANCELADO and status_atual != STATUS_CANCELADO:
        notification_service.pedido_cancelado(pedido_id)
