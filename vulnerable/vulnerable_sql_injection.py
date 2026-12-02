import sqlite3


def init_db():
    """Crea la base de ejemplo (users.db) con datos de prueba. Agregado para poder ejecutar el laboratorio."""
    conn = sqlite3.connect('users.db')
    cursor = conn.cursor()
    cursor.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, username TEXT, email TEXT, password TEXT, role TEXT)")
    if cursor.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        cursor.executemany(
            "INSERT INTO users (username, email, password, role) VALUES (?, ?, ?, ?)",
            [('alice', 'alice@securedev.cl', 'alice123', 'user'),
             ('bob', 'bob@securedev.cl', 'bob123', 'user'),
             ('admin', 'admin@securedev.cl', 'admin123', 'admin')])
    conn.commit()
    conn.close()


# ---- Código original entregado (función sin modificar) ----
def get_user_info(username):
    conn = sqlite3.connect('users.db')
    cursor = conn.cursor()
    # VULNERABILIDAD: La variable username se inserta directamente en la consulta SQL sin sanitización
    query = f"SELECT * FROM users WHERE username = '{username}'"
    cursor.execute(query)
    result = cursor.fetchall()
    conn.close()
    return result


# Se agregó la guarda __main__ para poder importar la función desde la aplicación web y las pruebas.
if __name__ == "__main__":
    init_db()
    username = input("Enter username: ")
    user_info = get_user_info(username)
    print(user_info)
