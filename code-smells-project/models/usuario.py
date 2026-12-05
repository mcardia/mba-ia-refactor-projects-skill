"""User persistence (table usuarios). The password hash never leaves this module's callers
through to_dict()."""
from werkzeug.security import check_password_hash, generate_password_hash

from config.constants import TIPO_CLIENTE
from database.connection import transaction

CAMPOS_PUBLICOS = ("id", "nome", "email", "tipo", "criado_em")
CAMPOS_LOGIN = ("id", "nome", "email", "tipo")


def to_dict(row, campos=CAMPOS_PUBLICOS):
    return {campo: row[campo] for campo in campos}


def listar(conn):
    return [to_dict(row) for row in conn.execute("SELECT * FROM usuarios")]


def buscar_registro(conn, usuario_id):
    """Full row (including the hash) for authentication code only."""
    return conn.execute("SELECT * FROM usuarios WHERE id = ?", (usuario_id,)).fetchone()


def buscar_por_id(conn, usuario_id):
    row = buscar_registro(conn, usuario_id)
    return to_dict(row) if row else None


def existe(conn, usuario_id):
    return conn.execute("SELECT 1 FROM usuarios WHERE id = ?", (usuario_id,)).fetchone() is not None


def autenticar(conn, email, senha):
    """Returns the matching row, or None. Hash comparison is constant time."""
    for row in conn.execute("SELECT * FROM usuarios WHERE email = ?", (email,)):
        if row["senha"] and check_password_hash(row["senha"], senha):
            return row
    return None


def criar(conn, nome, email, senha, tipo=TIPO_CLIENTE):
    with transaction(conn):
        cursor = conn.execute(
            "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
            (nome, email, generate_password_hash(senha), tipo))
    return cursor.lastrowid
