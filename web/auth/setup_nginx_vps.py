#!/usr/bin/env python3
# VPS nginx setup script — run via: curl -sf <github_raw_url> | python3 -
# Adds /api/mos/login proxy_pass block to moz.z12.agency nginx config
import subprocess, sys, os

CONF = '/etc/nginx/sites-available/mos.z12.agency'
PROXY_BLOCK = """
    location /api/mos/login {
        proxy_pass http://127.0.0.1:5679;
        proxy_set_header Host $host;
        proxy_set_header Content-Type $content_type;
    }"""

if not os.path.exists(CONF):
    print('NGINX:CONF_NOT_FOUND ' + CONF)
    sys.exit(1)

with open(CONF) as f:
    content = f.read()

if '/api/mos/login' in content:
    print('NGINX:ALREADY_DONE')
    sys.exit(0)

# Insert before the closing brace of the server block
# Find last } and insert before it
idx = content.rfind('}')
if idx == -1:
    print('NGINX:PARSE_ERROR no closing brace found')
    sys.exit(1)

new_content = content[:idx] + PROXY_BLOCK + '\n' + content[idx:]

with open(CONF, 'w') as f:
    f.write(new_content)
print('NGINX:WRITTEN')

r = subprocess.run(['nginx', '-t'], capture_output=True, text=True)
if r.returncode != 0:
    print('NGINX:TEST_FAIL ' + r.stderr.strip())
    # Restore original
    with open(CONF, 'w') as f:
        f.write(content)
    sys.exit(1)
print('NGINX:TEST_OK')

subprocess.run(['systemctl', 'reload', 'nginx'])
print('NGINX:RELOADED')
print('STEP2:DONE')
