#!/usr/bin/env python3
# Fix: Move location /api/mos/login to HTTPS server block (was wrongly in HTTP redirect block)
import subprocess, re

NGINX_CONF = '/etc/nginx/sites-available/mos.z12.agency'

with open(NGINX_CONF) as f:
    content = f.read()

# Remove the incorrectly placed login block from wherever it is
content = re.sub(
    r'\s*location /api/mos/login \{[^}]*\}',
    '',
    content
)

# Remove leftover empty lines
content = re.sub(r'\n{3,}', '\n\n', content)

# Insert the login location in the HTTPS server block:
# Find the first occurrence of "listen 443 ssl" (or "[::]:443 ssl") and
# find the matching closing } of that server block.
# Strategy: insert BEFORE the first "listen [::]:443 ssl;" line inside the HTTPS block.
# Actually simpler: insert BEFORE "index index.html;" in the HTTPS server block.
LOGIN_BLOCK = '''
    location /api/mos/login {
        proxy_pass http://127.0.0.1:5679;
        proxy_set_header Host $host;
        proxy_read_timeout 30s;
    }
'''

# Insert before "index index.html;" (which is in the HTTPS block)
if 'index index.html;' in content:
    content = content.replace('index index.html;', LOGIN_BLOCK.rstrip() + '\n\n    index index.html;', 1)
    print('Inserted login block before index directive')
else:
    print('ERROR: Could not find insertion point')
    exit(1)

with open(NGINX_CONF, 'w') as f:
    f.write(content)

# Test config
r = subprocess.run(['nginx', '-t'], capture_output=True, text=True)
print(r.stdout + r.stderr)
if r.returncode != 0:
    print('NGINX CONFIG TEST FAILED')
    exit(1)

# Reload
r2 = subprocess.run(['systemctl', 'reload', 'nginx'], capture_output=True, text=True)
print('Reload:', r2.returncode, r2.stdout + r2.stderr)

# Quick test
import urllib.request, json
try:
    req = urllib.request.Request(
        'http://127.0.0.1:5679/api/mos/login',
        data=json.dumps({'email':'test@test.com','password':'wrong'}).encode(),
        headers={'Content-Type': 'application/json'}
    )
    resp = urllib.request.urlopen(req)
    print('Direct service test:', resp.status)
except Exception as e:
    print('Direct service response:', e)

print('NGINX:FIXED')
