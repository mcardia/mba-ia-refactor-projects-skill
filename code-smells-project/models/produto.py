"""Product persistence (table produtos)."""
from database.connection import transaction
from utils.errors import ConflictError

CAMPOS = ("id", "nome", "descricao", "preco", "estoque", "categoria", "ativo", "criado_em")


def to_dict(row):
    return {campo: row[campo] for campo in CAMPOS}


def listar(conn):
    return [to_dict(row) for row in conn.execute("SELECT * FROM produtos")]


def buscar_por_id(conn, produto_id):
    row = conn.execute("SELECT * FROM produtos WHERE id = ?", (produto_id,)).fetchone()
    return to_dict(row) if row else None


def buscar_por_ids(conn, produto_ids):
    ids = list(set(produto_ids))
    placeholders = ", ".join("?" for _ in ids)
    rows = conn.execute(f"SELECT * FROM produtos WHERE id IN ({placeholders})", ids)
    return {row["id"]: to_dict(row) for row in rows}


def pesquisar(conn, termo, categoria=None, preco_min=None, preco_max=None):
    clauses, params = ["1=1"], []
    if termo:
        clauses.append("(nome LIKE ? OR descricao LIKE ?)")
        params += [f"%{termo}%", f"%{termo}%"]
    if categoria:
        clauses.append("categoria = ?")
        params.append(categoria)
    if preco_min is not None:
        clauses.append("preco >= ?")
        params.append(preco_min)
    if preco_max is not None:
        clauses.append("preco <= ?")
        params.append(preco_max)
    rows = conn.execute("SELECT * FROM produtos WHERE " + " AND ".join(clauses), params)
    return [to_dict(row) for row in rows]


def criar(conn, nome, descricao, preco, estoque, categoria):
    with transaction(conn):
        cursor = conn.execute(
            "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) "
            "VALUES (?, ?, ?, ?, ?)", (nome, descricao, preco, estoque, categoria))
    return cursor.lastrowid


def atualizar(conn, produto_id, nome, descricao, preco, estoque, categoria):
    with transaction(conn):
        cursor = conn.execute(
            "UPDATE produtos SET nome = ?, descricao = ?, preco = ?, estoque = ?, categoria = ? "
            "WHERE id = ?", (nome, descricao, preco, estoque, categoria, produto_id))
    return cursor.rowcount > 0


def deletar(conn, produto_id):
    """Deletes a product unless order items reference it (no orphan items)."""
    with transaction(conn):
        vinculado = conn.execute(
            "SELECT 1 FROM itens_pedido WHERE produto_id = ? LIMIT 1", (produto_id,)).fetchone()
        if vinculado:
            raise ConflictError("Produto possui pedidos vinculados e não pode ser deletado")
        cursor = conn.execute("DELETE FROM produtos WHERE id = ?", (produto_id,))
    return cursor.rowcount > 0
