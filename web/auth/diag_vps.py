#!/usr/bin/env python3
# Diagnostic: writes results to /var/www/mos/diag.html (readable via browser)
import subprocess, os, json, urllib.request

OUT = '/var/www/mos/diag.html'
lines = []

def run(cmd):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    return (r.stdout + r.stderr).strip()

# 1. Service status
lines.append('<h2>systemctl status mos-auth</h2><pre>' + run('systemctl status mos-auth --no-pager -l') + '</pre>')

# 2. Port check
lines.append('<h2>Port 5679 listeners</h2><pre>' + run('ss -tlnp | grep 5679 || echo "NOT LISTENING"') + '</pre>')

# 3. auth_service.py last 30 lines
lines.append('<h2>auth_service.py tail</h2><pre>' + run('tail -40 /opt/mos-pipeline/auth/auth_service.py') + '</pre>')

# 4. Direct curl test
lines.append('<h2>curl POST 127.0.0.1:5679/api/mos/login</h2><pre>')
r = subprocess.run(
    ['curl', '-s', '-w', '\nHTTP_STATUS:%{http_code}',
     '-X', 'POST', 'http://127.0.0.1:5679/api/mos/login',
     '-H', 'Content-Type: application/json',
     '--data-raw', '{"email":"test@x.com","password":"wrong"}'],
    capture_output=True, text=True
)
lines.append((r.stdout + r.stderr) + '</pre>')

# 5. nginx proxy config block
lines.append('<h2>nginx mos.z12.agency config (api block)</h2><pre>')
lines.append(run("grep -A10 'api/mos' /etc/nginx/sites-available/mos.z12.agency || echo 'NOT FOUND'") + '</pre>')

# 6. nginx error log
lines.append('<h2>nginx error.log (last 20 lines)</h2><pre>' + run('tail -20 /var/log/nginx/error.log') + '</pre>')

# 7. journalctl for mos-auth
lines.append('<h2>journalctl mos-auth (last 20)</h2><pre>' + run('journalctl -u mos-auth -n 20 --no-pager') + '</pre>')

html = '<html><body style="font-family:monospace;background:#111;color:#0f0;padding:1em">'
html += '<h1>MOS Auth Diagnostic</h1>'
html += ''.join(lines)
html += '</body></html>'

os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, 'w').write(html)
print(f'Diagnostic written to {OUT}')
