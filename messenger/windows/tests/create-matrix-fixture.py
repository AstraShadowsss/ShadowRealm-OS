"""Create a disposable loopback-only Synapse fixture on Linux/WSL.

Run with a Python environment containing matrix-synapse==1.166.0 and PyYAML.
The output directory must not exist. No credentials are printed.
"""
import argparse
import hashlib
import hmac
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import time
import urllib.request
import yaml

parser = argparse.ArgumentParser()
parser.add_argument("directory", type=Path)
args = parser.parse_args()
root = args.directory.resolve()
root.mkdir(mode=0o700)
subprocess.run([sys.executable, "-m", "synapse.app.homeserver", "--server-name", "localhost",
                "--config-path", str(root / "homeserver.yaml"), "--generate-config", "--report-stats", "no"],
               cwd=root, check=True, stdout=subprocess.DEVNULL)
for command in [
    ["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "2", "-subj", "/CN=Messenger test CA",
     "-addext", "basicConstraints=critical,CA:TRUE", "-addext", "keyUsage=critical,keyCertSign,cRLSign",
     "-keyout", str(root / "ca.key"), "-out", str(root / "ca.crt")],
    ["openssl", "req", "-new", "-newkey", "rsa:2048", "-nodes", "-subj", "/CN=localhost",
     "-keyout", str(root / "server.key"), "-out", str(root / "server.csr")],
]:
    subprocess.run(command, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
(root / "server.ext").write_text("basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature,keyEncipherment\nsubjectAltName=DNS:localhost,IP:127.0.0.1,IP:10.0.2.2\nextendedKeyUsage=serverAuth\n")
subprocess.run(["openssl", "x509", "-req", "-in", str(root / "server.csr"), "-CA", str(root / "ca.crt"),
                "-CAkey", str(root / "ca.key"), "-CAcreateserial", "-out", str(root / "server.crt"),
                "-days", "2", "-extfile", str(root / "server.ext")],
               check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
config = yaml.safe_load((root / "homeserver.yaml").read_text())
secret = secrets.token_hex(32)
config.update({
    "public_baseurl": "https://localhost:18448/", "report_stats": False,
    "enable_registration": True, "enable_registration_without_verification": True,
    "registration_shared_secret": secret, "trusted_key_servers": [],
    "federation_domain_whitelist": [], "suppress_key_server_warning": True,
    "url_preview_enabled": False, "tls_certificate_path": str(root / "server.crt"),
    "tls_private_key_path": str(root / "server.key"),
    "listeners": [
        {"port": port, "bind_addresses": ["127.0.0.1"], "tls": tls, "type": "http",
         "resources": [{"names": ["client"], "compress": False}]}
        for port, tls in [(18008, False), (18448, True)]
    ],
    "rc_login": {name: {"per_second": 100, "burst_count": 1000}
                 for name in ["account", "address", "failed_attempts"]},
})
(root / "homeserver.yaml").write_text(yaml.safe_dump(config))
os.chmod(root / "homeserver.yaml", 0o600)
with (root / "server-output.log").open("ab") as log:
    proc = subprocess.Popen([sys.executable, "-m", "synapse.app.homeserver", "--config-path", str(root / "homeserver.yaml")],
                            cwd=root, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
(root / "server.pid").write_text(str(proc.pid))
for _ in range(45):
    try:
        urllib.request.urlopen("http://127.0.0.1:18008/_matrix/client/versions", timeout=2).read()
        break
    except OSError:
        if proc.poll() is not None:
            raise SystemExit("Synapse exited; inspect the private fixture log.")
        time.sleep(1)
else:
    raise SystemExit("Synapse did not become ready; inspect the private fixture log.")
fixture = {"server": "https://localhost:18448"}
for prefix, name in [("", "qa_alice"), ("bob_", "qa_bob"), ("recovery_", "qa_recovery")]:
    password = secrets.token_urlsafe(24)
    url = "http://127.0.0.1:18008/_synapse/admin/v1/register"
    nonce = json.load(urllib.request.urlopen(url))["nonce"]
    mac = hmac.new(secret.encode(), b"\0".join([nonce.encode(), name.encode(), password.encode(), b"notadmin"]), hashlib.sha1).hexdigest()
    body = json.dumps({"nonce": nonce, "username": name, "password": password, "admin": False, "mac": mac}).encode()
    with urllib.request.urlopen(urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}), timeout=15) as response:
        response.read()
    fixture[prefix + "username"] = name
    fixture[prefix + "password"] = password
(root / "accounts.json").write_text(json.dumps(fixture))
os.chmod(root / "accounts.json", 0o600)
print("Disposable TLS Matrix fixture ready on loopback; non-admin test accounts created.")
