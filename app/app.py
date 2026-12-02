import json
import logging
import os
import re
import secrets
import time
from datetime import datetime, timezone

from flask import Flask, Response, g, jsonify, request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

from db import get_user_info, init_db

app = Flask(__name__)
# FIX-03: secreto desde variable de entorno (si no existe, se genera uno aleatorio en cada arranque)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY') or secrets.token_hex(32)
logging.basicConfig(level=logging.INFO, format='%(message)s')
log = logging.getLogger('securedev')
init_db()

# ---------- Métricas para Prometheus / Grafana ----------
HTTP_REQUESTS = Counter('http_requests_total', 'Total de solicitudes HTTP', ['method', 'route', 'status'])
ATTACKS_BLOCKED = Counter('attacks_blocked_total', 'Ataques detectados y bloqueados', ['type'])
LATENCY = Histogram('http_request_duration_seconds', 'Latencia de las solicitudes', ['route'])

# ---------- Detección de patrones de ataque (defensa en profundidad) ----------
PATTERNS = {
    'sqli': re.compile(r"('|%27|--|\bunion\b|\bselect\b|\bor\b\s+\d+\s*=\s*\d+)", re.I),
    'xss': re.compile(r"(<|%3c)\s*(script|img|svg|iframe)|onerror\s*=|javascript:", re.I),
    'cmdi': re.compile(r"(;|&&|\||`|\$\()"),
    'traversal': re.compile(r"\.\.[/\\]"),
}


@app.before_request
def before():
    g.start = time.perf_counter()
    if request.path == '/metrics':
        return None
    for value in request.args.values():
        for attack, pattern in PATTERNS.items():
            if pattern.search(value):
                ATTACKS_BLOCKED.labels(attack).inc()
                log.warning(json.dumps({'evento': 'ataque_bloqueado', 'tipo': attack, 'ip': request.remote_addr,
                                        'ruta': request.path, 'fecha': datetime.now(timezone.utc).isoformat()}))
                return jsonify(error='Solicitud bloqueada por política de seguridad'), 400
    return None


@app.after_request
def after(resp):
    route = request.url_rule.rule if request.url_rule else 'no_encontrada'
    HTTP_REQUESTS.labels(request.method, route, resp.status_code).inc()
    if hasattr(g, 'start'):
        LATENCY.labels(route).observe(time.perf_counter() - g.start)
    # FIX-05: cabeceras de seguridad
    resp.headers['Content-Security-Policy'] = "default-src 'self'; frame-ancestors 'none'; form-action 'self'"
    resp.headers['X-Content-Type-Options'] = 'nosniff'
    resp.headers['X-Frame-Options'] = 'DENY'
    resp.headers['Referrer-Policy'] = 'no-referrer'
    resp.headers['Permissions-Policy'] = 'geolocation=(), camera=(), microphone=()'
    resp.headers['Cross-Origin-Resource-Policy'] = 'same-origin'
    resp.headers['Cache-Control'] = 'no-store'
    return resp


@app.route('/')
def index():
    return ('<h1>SecureDev App</h1><ul>'
            '<li><a href="/user?username=alice">/user?username=alice</a></li>'
            '<li><a href="/health">/health</a></li></ul>')


@app.route('/health')
def health():
    return jsonify(status='ok')


@app.route('/metrics')
def metrics():
    return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)


@app.route('/user')
def user():
    try:
        return jsonify(get_user_info(request.args.get('username', '')))
    except ValueError:
        return jsonify(error='Parámetro username inválido'), 400


@app.route('/error')
def error():
    raise RuntimeError('fallo interno')


# FIX-05: respuesta genérica, sin stack trace
@app.errorhandler(Exception)
def handle_error(exc):
    from werkzeug.exceptions import HTTPException
    if isinstance(exc, HTTPException):
        return jsonify(error=exc.name), exc.code
    log.exception('error interno')
    return jsonify(error='Error interno'), 500


if __name__ == '__main__':
    # FIX-04: sin debug; en contenedor se usa gunicorn
    app.run(host='127.0.0.1', port=5000)
