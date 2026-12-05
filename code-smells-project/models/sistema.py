"""Maintenance queries: health counts, database reset, read-only admin SQL."""
import sqlite3

from database.connection import transaction
from utils.errors import ValidationError

# sqlite3 authorizer: only reading is allowed, and password hashes read as NULL.
_ACOES_PERMITIDAS = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION}


def _somente_leitura(acao, arg1, arg2, _db, _trigger):
    if acao == sqlite3.SQLITE_READ and arg1 == "usuarios" and arg2 == "senha":
        return sqlite3.SQLITE_IGNORE
    return sqlite3.SQLITE_OK if acao in _ACOES_PERMITIDAS else sqlite3.SQLITE_DENY


def contagens(conn):
    row = conn.execute(
        "SELECT (SELECT COUNT(*) FROM produtos) AS produtos, "
        "(SELECT COUNT(*) FROM usuarios) AS usuarios, "
        "(SELECT COUNT(*) FROM pedidos) AS pedidos").fetchone()
    return {"produtos": row["produtos"], "usuarios": row["usuarios"], "pedidos": row["pedidos"]}


def resetar(conn):
    with transaction(conn):
        for tabela in ("itens_pedido", "pedidos", "produtos", "usuarios"):
            conn.execute(f"DELETE FROM {tabela}")  # fixed whitelist, no user input


def consultar_somente_leitura(database_path, sql):
    """Runs one read-only statement on a separate read-only connection."""
    conn = sqlite3.connect(f"file:{database_path}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    conn.set_authorizer(_somente_leitura)
    try:
        rows = conn.execute(sql).fetchall()
        return [dict(row) for row in rows]
    except (sqlite3.DatabaseError, sqlite3.ProgrammingError, sqlite3.Warning) as err:
        raise ValidationError("Query inválida ou não permitida (somente uma consulta SELECT)") from err
    finally:
        conn.close()
