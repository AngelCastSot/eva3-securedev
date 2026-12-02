"""Resume el reporte JSON de OWASP ZAP y falla (exit 1) si hay alertas de riesgo ALTO."""
import json
import sys

path = sys.argv[1] if len(sys.argv) > 1 else 'reports/zap-report.json'
with open(path, encoding='utf-8') as f:
    data = json.load(f)
alerts = [a for s in data.get('site', []) for a in s.get('alerts', [])]
nombres = {3: 'ALTO', 2: 'MEDIO', 1: 'BAJO', 0: 'INFORMATIVO'}
conteo = {3: 0, 2: 0, 1: 0, 0: 0}
print('================ RESUMEN OWASP ZAP ================')
for a in sorted(alerts, key=lambda x: -int(x['riskcode'])):
    r = int(a['riskcode'])
    conteo[r] += 1
    print(f"[{nombres[r]}] {a['name']}  (instancias: {a.get('count', len(a.get('instances', [])))})")
print('---------------------------------------------------')
print(f"ALTO: {conteo[3]} | MEDIO: {conteo[2]} | BAJO: {conteo[1]} | INFO: {conteo[0]}")
print('===================================================')
if conteo[3] > 0:
    print('Se encontraron vulnerabilidades de riesgo ALTO', file=sys.stderr)
    sys.exit(1)
