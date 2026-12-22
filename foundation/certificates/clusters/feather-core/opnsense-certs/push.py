"""Copy the cert-manager GUI certificates onto the OPNsense firewalls.

For every target the job looks up the certificate entry with refid CERT_REFID
(the one the web GUI uses), compares it with the cert-manager leaf and, only
when they differ, replaces certificate and key through the Trust API
(action import). The API user cert-push holds only "System: Trust:
Certificates". The GUI picks the new certificate up at the nightly
"webgui restart" cron job on each firewall (04:30), well before the 10 days of
slack run out. Exit code 1 if any target failed.
"""
import base64
import json
import os
import sys
import urllib.request
import ssl
from pathlib import Path

REFID = os.environ["CERT_REFID"]
CTX = ssl.create_default_context(cafile="/etc/olf-root/ca.crt")
AUTH = "Basic " + base64.b64encode(
    f"{os.environ['OPNSENSE_API_KEY']}:{os.environ['OPNSENSE_API_SECRET']}".encode()
).decode()
END = "-----END CERTIFICATE-----"


def call(host, path, body=None):
    headers = {"Authorization": AUTH}
    data = None
    if body is not None:
        # OPNsense answers 400 to a GET that carries a JSON content type.
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode()
    req = urllib.request.Request(
        f"https://{host}:8444/api/{path}",
        data=data,
        headers=headers,
        method="GET" if body is None else "POST",
    )
    with urllib.request.urlopen(req, context=CTX, timeout=30) as resp:
        return json.load(resp)


def leaf_only(pem):
    # tls.crt holds leaf + intermediate; the API takes exactly one certificate and
    # OPNsense adds the intermediate from its own CA store.
    return pem[: pem.index(END) + len(END)] + "\n"


failed = False
for host in os.environ["TARGETS"].split():
    short = host.split(".")[0]
    src = Path("/certs") / short
    leaf = leaf_only((src / "tls.crt").read_text())
    key = (src / "tls.key").read_text()
    try:
        rows = call(host, "trust/cert/search")["rows"]
        row = next(r for r in rows if r.get("refid") == REFID)
        current = call(host, f"trust/cert/get/{row['uuid']}")["cert"]["crt_payload"]
        if current.strip() == leaf.strip():
            print(f"{host}: up to date")
            continue
        result = call(
            host,
            f"trust/cert/set/{row['uuid']}",
            {"cert": {"action": "import", "crt_payload": leaf, "prv_payload": key}},
        )
        if result.get("result") != "saved":
            raise RuntimeError(f"API answered {result}")
        print(f"{host}: pushed new certificate (GUI reloads at the nightly cron job)")
    except Exception as exc:  # noqa: BLE001 - report per target, keep going
        print(f"{host}: FAILED: {exc}", file=sys.stderr)
        failed = True

sys.exit(1 if failed else 0)
