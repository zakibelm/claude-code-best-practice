#!/usr/bin/env python3
# VPS setup script — run via: curl -sf <github_raw_url> | python3 -
# Sets up MOS auth service: dirs, auth_service.py, SQLite DB, systemd unit
import os, sqlite3, hashlib, subprocess, time

A = '/opt/mos-pipeline/auth'
D = '/opt/mos-pipeline/data'
os.makedirs(A, exist_ok=True)
os.makedirs(D, exist_ok=True)

open(A + '/auth_service.py', 'w').write('''#!/usr/bin/env python3
"""MOS Auth Service - SQLite backend, port 5679"""
import sqlite3, hashlib, json, os, time
from http.server import HTTPServer, BaseHTTPRequestHandler

DB = "/opt/mos-pipeline/data/users.db"
SECRET = "mos_jwt_secret_test_2024"

def hash_pw(pw):
    return hashlib.sha256((pw + "mos_salt_2024").encode()).hexdigest()

def init_db():
    os.makedirs(os.path.dirname(DB), exist_ok=True)
    con = sqlite3.connect(DB)
    con.execute("""CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        created_at INTEGER DEFAULT (strftime(\'%s\',\'now\'))
    )""")
    con.commit()
    con.close()

def get_user(email):
    con = sqlite3.connect(DB)
    row = con.execute("SELECT email, password_hash FROM users WHERE email=?", (email,)).fetchone()
    con.close()
    return row

def make_token(email):
    import base64
    payload = json.dumps({"email": email, "exp": int(time.time()) + 86400})
    sig = hashlib.sha256((payload + SECRET).encode()).hexdigest()[:16]
    return base64.b64encode((payload + "." + sig).encode()).decode()

class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def do_POST(self):
        if self.path not in ("/login", "/api/mos/login"):
            self.send_response(404); self.end_headers(); return
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length)
        try:
            data = json.loads(body)
        except Exception:
            self._json(400, {"error": "invalid json"}); return
        email = (data.get("email") or "").strip().lower()
        pw = data.get("password") or ""
        if not email or not pw:
            self._json(400, {"error": "Courriel et mot de passe requis."}); return
        row = get_user(email)
        if not row or row[1] != hash_pw(pw):
            self._json(401, {"error": "Identifiants invalides."}); return
        token = make_token(email)
        self._json(200, {"token": token, "redirect": "/dashboard"})

    def _json(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

class ReusableHTTPServer(HTTPServer):
    allow_reuse_address = True

if __name__ == "__main__":
    init_db()
    print("MOS Auth listening on :5679")
    ReusableHTTPServer(("127.0.0.1", 5679), Handler).serve_forever()
''')
print('PY:OK')

con = sqlite3.connect(D + '/users.db')
con.execute('CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY AUTOINCREMENT,email TEXT UNIQUE NOT NULL,password_hash TEXT NOT NULL)')
con.execute('INSERT OR REPLACE INTO users(email,password_hash) VALUES(?,?)',
            ('zakibelm66@gmail.com', hashlib.sha256(('zakibelme@1204' + 'mos_salt_2024').encode()).hexdigest()))
con.commit()
con.close()
print('DB:OK')

open('/etc/systemd/system/mos-auth.service', 'w').write(
    '[Unit]\nDescription=MOS Auth\nAfter=network.target\n'
    '[Service]\nExecStart=/usr/bin/python3 /opt/mos-pipeline/auth/auth_service.py\n'
    'Restart=always\nUser=root\n'
    '[Install]\nWantedBy=multi-user.target\n'
)
subprocess.run(['systemctl', 'daemon-reload'])
subprocess.run(['systemctl', 'enable', 'mos-auth'])
subprocess.run(['fuser', '-k', '5679/tcp'], capture_output=True)
subprocess.run(['systemctl', 'reset-failed', 'mos-auth'], capture_output=True)
subprocess.run(['systemctl', 'restart', 'mos-auth'])
time.sleep(2)
r = subprocess.run(['systemctl', 'is-active', 'mos-auth'], capture_output=True, text=True)
print('SVC:' + ('OK' if r.returncode == 0 else 'FAIL') + ' ' + r.stdout.strip())
print('STEP1:DONE')
