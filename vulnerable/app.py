# ⚠️ APLICACIÓN VULNERABLE INTENCIONAL - SOLO PARA LABORATORIO OCY1102
from flask import Flask, request, jsonify
from vulnerable_sql_injection import get_user_info, init_db

# VULN-03: secreto hardcodeado en el código fuente
SECRET_KEY = "super-secret-key-123"

app = Flask(__name__)
app.config['SECRET_KEY'] = SECRET_KEY
init_db()


@app.route('/')
def index():
    return ('<h1>SecureDev App</h1><ul>'
            '<li><a href="/user?username=alice">/user?username=alice</a></li>'
            '<li><a href="/health">/health</a></li></ul>')


@app.route('/health')
def health():
    return jsonify(status='ok')


@app.route('/user')
def user():
    username = request.args.get('username', '')
    # VULN-01 (SQL Injection) y VULN-02 (SELECT * devuelve también la contraseña en texto plano)
    return jsonify(get_user_info(username))


@app.route('/error')
def error():
    raise RuntimeError('fallo interno')


if __name__ == '__main__':
    # VULN-04: modo debug activo (consola Werkzeug / stack traces) y escucha en todas las interfaces
    app.run(host='0.0.0.0', port=5000, debug=True)
