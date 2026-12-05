"""Order persistence (tables pedidos, itens_pedido)."""
from config.constants import STATUS_APROVADO, STATUS_CANCELADO, STATUS_PENDENTE
from utils.errors import ValidationError

PEDIDOS_COM_ITENS = """
    SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
           i.id AS item_id, i.produto_id, i.quantidade, i.preco_unitario,
           pr.nome AS produto_nome
    FROM pedidos p
    LEFT JOIN itens_pedido i ON i.pedido_id = p.id
    LEFT JOIN produtos pr ON pr.id = i.produto_id
"""


def _agrupar(rows):
    pedidos = {}
    for row in rows:
        pedido = pedidos.setdefault(row["id"], {
            "id": row["id"],
            "usuario_id": row["usuario_id"],
            "status": row["status"],
            "total": row["total"],
            "criado_em": row["criado_em"],
            "itens": [],
        })
        if row["item_id"] is not None:
            pedido["itens"].append({
                "produto_id": row["produto_id"],
                "produto_nome": row["produto_nome"] if row["produto_nome"] is not None
                else "Desconhecido",
                "quantidade": row["quantidade"],
                "preco_unitario": row["preco_unitario"],
            })
    return list(pedidos.values())


def listar(conn, usuario_id=None):
    if usuario_id is None:
        rows = conn.execute(PEDIDOS_COM_ITENS + " ORDER BY p.id, i.id")
    else:
        rows = conn.execute(PEDIDOS_COM_ITENS + " WHERE p.usuario_id = ? ORDER BY p.id, i.id",
                            (usuario_id,))
    return _agrupar(rows)


def buscar_status(conn, pedido_id):
    row = conn.execute("SELECT status FROM pedidos WHERE id = ?", (pedido_id,)).fetchone()
    return row["status"] if row else None


def inserir(conn, usuario_id, itens, precos):
    """Inside a caller's transaction: decrement stock conditionally, insert the order and items.
    itens: list of (produto_id, quantidade); precos: {produto_id: preco}."""
    for produto_id, quantidade in itens:
        cursor = conn.execute(
            "UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND estoque >= ?",
            (quantidade, produto_id, quantidade))
        if cursor.rowcount == 0:
            nome = conn.execute("SELECT nome FROM produtos WHERE id = ?",
                                (produto_id,)).fetchone()["nome"]
            raise ValidationError("Estoque insuficiente para " + str(nome))
    total = sum(precos[produto_id] * quantidade for produto_id, quantidade in itens)
    pedido_id = conn.execute(
        "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, ?, ?)",
        (usuario_id, STATUS_PENDENTE, total)).lastrowid
    conn.executemany(
        "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) "
        "VALUES (?, ?, ?, ?)",
        [(pedido_id, produto_id, quantidade, precos[produto_id]) for produto_id, quantidade in itens])
    return pedido_id, total


def atualizar_status(conn, pedido_id, novo_status):
    conn.execute("UPDATE pedidos SET status = ? WHERE id = ?", (novo_status, pedido_id))


def devolver_estoque(conn, pedido_id):
    """Inside a caller's transaction: put the order's quantities back in stock."""
    conn.execute(
        "UPDATE produtos SET estoque = estoque + COALESCE((SELECT SUM(quantidade) FROM itens_pedido "
        "WHERE pedido_id = ? AND produto_id = produtos.id), 0) "
        "WHERE id IN (SELECT produto_id FROM itens_pedido WHERE pedido_id = ?)",
        (pedido_id, pedido_id))


def estatisticas_vendas(conn):
    row = conn.execute(
        "SELECT COUNT(*) AS total_pedidos, COALESCE(SUM(total), 0) AS faturamento, "
        "SUM(CASE WHEN status = ? THEN 1 ELSE 0 END) AS pendentes, "
        "SUM(CASE WHEN status = ? THEN 1 ELSE 0 END) AS aprovados, "
        "SUM(CASE WHEN status = ? THEN 1 ELSE 0 END) AS cancelados FROM pedidos",
        (STATUS_PENDENTE, STATUS_APROVADO, STATUS_CANCELADO)).fetchone()
    return {
        "total_pedidos": row["total_pedidos"],
        "faturamento": row["faturamento"],
        "pendentes": row["pendentes"] or 0,
        "aprovados": row["aprovados"] or 0,
        "cancelados": row["cancelados"] or 0,
    }
