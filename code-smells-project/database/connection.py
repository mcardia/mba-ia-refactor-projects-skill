"""SQLite access: one connection per request, explicit transactions, schema, seed."""
import logging
import sqlite3
from contextlib import contextmanager

from flask import current_app, g
from werkzeug.security import generate_password_hash

logger = logging.getLogger(__name__)

SCHEMA = [
    """CREATE TABLE IF NOT EXISTS produtos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT,
        descricao TEXT,
        preco REAL,
        estoque INTEGER,
        categoria TEXT,
        ativo INTEGER DEFAULT 1,
        criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""",
    """CREATE TABLE IF NOT EXISTS usuarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT,
        email TEXT,
        senha TEXT,
        tipo TEXT DEFAULT 'cliente',
        criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""",
    """CREATE TABLE IF NOT EXISTS pedidos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        usuario_id INTEGER,
        status TEXT DEFAULT 'pendente',
        total REAL,
        criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""",
    """CREATE TABLE IF NOT EXISTS itens_pedido (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        pedido_id INTEGER,
        produto_id INTEGER,
        quantidade INTEGER,
        preco_unitario REAL
    )""",
]

PRODUTOS_INICIAIS = [
    ("Notebook Gamer", "Notebook potente para jogos", 5999.99, 10, "informatica"),
    ("Mouse Wireless", "Mouse sem fio ergonômico", 89.90, 50, "informatica"),
    ("Teclado Mecânico", "Teclado mecânico RGB", 299.90, 30, "informatica"),
    ("Monitor 27''", "Monitor 27 polegadas 144hz", 1899.90, 15, "informatica"),
    ("Headset Gamer", "Headset com microfone", 199.90, 25, "informatica"),
    ("Cadeira Gamer", "Cadeira ergonômica", 1299.90, 8, "moveis"),
    ("Webcam HD", "Webcam 1080p", 249.90, 20, "informatica"),
    ("Hub USB", "Hub USB 3.0 7 portas", 79.90, 40, "informatica"),
    ("SSD 1TB", "SSD NVMe 1TB", 449.90, 35, "informatica"),
    ("Camiseta Dev", "Camiseta estampa código", 59.90, 100, "vestuario"),
]

# Demo accounts (documented in the README); stored hashed, never in plaintext.
# The admin password comes from configuration (SEED_ADMIN_PASSWORD).
CLIENTES_INICIAIS = [
    ("João Silva", "joao@email.com", "123456", "cliente"),
    ("Maria Santos", "maria@email.com", "senha123", "cliente"),
]

HASH_PREFIXES = ("scrypt:", "pbkdf2:")


def open_connection(path):
    # isolation_level=None: no implicit transactions; writes use transaction() explicitly.
    conn = sqlite3.connect(path, isolation_level=None)
    conn.row_factory = sqlite3.Row
    return conn


def get_db():
    if "db" not in g:
        g.db = open_connection(current_app.config["DATABASE_PATH"])
    return g.db


def close_db(_exc=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


@contextmanager
def transaction(conn):
    """BEGIN IMMEDIATE ... COMMIT, rolled back on any exception."""
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    conn.execute("COMMIT")


def init_db(app):
    """Create the schema, seed an empty database and hash any legacy plaintext password."""
    conn = open_connection(app.config["DATABASE_PATH"])
    try:
        with transaction(conn):
            for statement in SCHEMA:
                conn.execute(statement)
            if conn.execute("SELECT COUNT(*) FROM produtos").fetchone()[0] == 0:
                conn.executemany(
                    "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) "
                    "VALUES (?, ?, ?, ?, ?)", PRODUTOS_INICIAIS)
                usuarios = [("Admin", "admin@loja.com", app.config["SEED_ADMIN_PASSWORD"], "admin")]
                conn.executemany(
                    "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
                    [(nome, email, generate_password_hash(senha), tipo)
                     for nome, email, senha, tipo in usuarios + CLIENTES_INICIAIS])
            legacy = [row for row in conn.execute("SELECT id, senha FROM usuarios")
                      if row["senha"] is not None
                      and not str(row["senha"]).startswith(HASH_PREFIXES)]
            for row in legacy:
                conn.execute("UPDATE usuarios SET senha = ? WHERE id = ?",
                             (generate_password_hash(str(row["senha"])), row["id"]))
            if legacy:
                logger.info("Hashed %d legacy plaintext password(s)", len(legacy))
    finally:
        conn.close()
    app.teardown_appcontext(close_db)
