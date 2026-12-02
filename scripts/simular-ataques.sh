#!/usr/bin/env bash
# Genera tráfico normal y ataques contra la app desplegada para que Grafana muestre incidentes.
# Uso: ./scripts/simular-ataques.sh [URL]   (por defecto http://localhost:5000)
URL="${1:-http://localhost:5000}"
echo "== Tráfico normal =="
for i in $(seq 1 20); do
  curl -s -o /dev/null "$URL/"; curl -s -o /dev/null "$URL/user?username=alice"; curl -s -o /dev/null "$URL/health"
done
echo "== SQL Injection =="
for i in $(seq 1 8); do curl -s -o /dev/null -G "$URL/user" --data-urlencode "username=' OR '1'='1"; done
echo "== SQL Injection (UNION) =="
for i in $(seq 1 4); do curl -s -o /dev/null -G "$URL/user" --data-urlencode "username=x' UNION SELECT 1,2,3,4,5--"; done
echo "== XSS =="
for i in $(seq 1 8); do curl -s -o /dev/null -G "$URL/user" --data-urlencode "username=<script>alert(1)</script>"; done
echo "== Inyección de comandos =="
for i in $(seq 1 6); do curl -s -o /dev/null -G "$URL/user" --data-urlencode "username=alice;id"; done
echo "== Path traversal =="
for i in $(seq 1 5); do curl -s -o /dev/null -G "$URL/user" --data-urlencode "username=../../etc/passwd"; done
echo "== Errores 5xx =="
for i in $(seq 1 5); do curl -s -o /dev/null "$URL/error"; done
echo "Listo. Revisa el dashboard de Grafana (http://localhost:3001)."
