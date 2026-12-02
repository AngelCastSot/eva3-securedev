"""Acceso a datos seguro (corrección de vulnerable_sql_injection.py)."""
import os
import re
import sqlite3
from contextlib import closing

from werkzeug.security import generate_password_hash

USERNAME_RE = re.compile(r'^[A-Za-z0-9_.-]{1,32}$')


def _db_path():
    return os.environ.get('DB_PATH', 'users.db')


def init_db():
    with closing(sqlite3.connect(_db_path())) as conn:
        cur = conn.cursor()
        cur.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, username TEXT, email TEXT, password_hash TEXT, role TEXT)")
        if cur.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
            cur.executemany(
                "INSERT INTO users (username, email, password_hash, role) VALUES (?, ?, ?, ?)",
                [('alice', 'alice@securedev.cl', generate_password_hash('Alice#2024'), 'user'),
                 ('bob', 'bob@securedev.cl', generate_password_hash('Bob#2024'), 'user'),
                 ('admin', 'admin@securedev.cl', generate_password_hash('Adm1n#2024'), 'admin')])
        conn.commit()


def get_user_info(username):
    # FIX-01: validación de entrada (lista blanca de caracteres)
    if not isinstance(username, str) or not USERNAME_RE.match(username):
        raise ValueError('username inválido')
    with closing(sqlite3.connect(_db_path())) as conn:
        cursor = conn.cursor()
        # FIX-01: consulta parametrizada, el valor nunca se concatena en el SQL
        # FIX-02: columnas explícitas, sin exponer contraseñas ni hashes
        cursor.execute("SELECT id, username, email FROM users WHERE username = ?", (username,))
        return [{'id': r[0], 'username': r[1], 'email': r[2]} for r in cursor.fetchall()]
