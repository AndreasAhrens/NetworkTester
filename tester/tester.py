import socket, ssl, sys, json, time, subprocess
from urllib.request import urlopen, Request
from datetime import datetime

TARGETS_DNS = ["httpbin.org", "api64.ipify.org", "api.github.com", "api.openai.com"]
TARGETS_HTTPS = [
    ("https://httpbin.org/get", 200),
    ("https://api64.ipify.org?format=json", 200),
]
TCP_PROBES = [("1.1.1.1", 443, "Cloudflare 443"), ("8.8.8.8", 443, "Google DNS 443")]

def banner(title):
    print(f"\n\033[1;36m[{datetime.utcnow().isoformat()}Z] ===== {title} =====\033[0m", flush=True)

def run(cmd):
    print(f"$ {cmd}", flush=True)
    try:
        out = subprocess.check_output(cmd, shell=True, stderr=subprocess.STDOUT, timeout=10)
        print(out.decode(errors="ignore"), flush=True)
    except Exception as e:
        print(f"(command failed: {e})", flush=True)

def try_dns(name):
    start = time.time()
    try:
        ip = socket.gethostbyname(name)
        print(f"[DNS] {name} → {ip} ({int((time.time()-start)*1000)} ms)", flush=True)
        return True
    except Exception as e:
        print(f"[DNS][FAIL] {name}: {e}", flush=True)
        return False

def try_https(url, expect_status=200):
    start = time.time()
    try:
        req = Request(url, headers={"User-Agent": "net-tester/1.0"})
        with urlopen(req, timeout=10, context=ssl.create_default_context()) as r:
            status = r.getcode()
            ms = int((time.time() - start) * 1000)
            snippet = r.read(150)
        ok = (status == expect_status)
        print(f"[HTTPS] {url} → {status} ({ms} ms) sample={snippet!r}", flush=True)
        return ok
    except Exception as e:
        print(f"[HTTPS][FAIL] {url}: {e}", flush=True)
        return False

def try_tcp(host, port, label):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(4)
    try:
        s.connect((host, port))
        s.close()
        print(f"[TCP] {label} {host}:{port} → CONNECT OK", flush=True)
        return True
    except Exception as e:
        print(f"[TCP][FAIL] {label} {host}:{port}: {e}", flush=True)
        return False

def loop():
    while True:
        banner("/etc/resolv.conf")
        run("cat /etc/resolv.conf")

        banner("ROUTING TABLE")
        run("ip route")

        banner("PING TESTS")
        for h in ["1.1.1.1", "8.8.8.8", "github.com"]:
            run(f"ping -c 2 -w 5 {h}")

        banner("DNS TESTS")
        dns_ok = all(try_dns(n) for n in TARGETS_DNS)

        banner("HTTPS TESTS")
        https_ok = all(try_https(u, s) for u, s in TARGETS_HTTPS)
        https_ok = try_https("https://api.openai.com/v1/models", 401) and https_ok

        banner("RAW TCP PROBES")
        tcp_ok = all(try_tcp(h, p, lbl) for h, p, lbl in TCP_PROBES)

        summary = {"dns_ok": dns_ok, "https_ok": https_ok, "tcp_ok": tcp_ok}
        banner("SUMMARY")
        print(json.dumps(summary, indent=2), flush=True)

        print("\033[32m--- Sleeping 60 s before next run ---\033[0m", flush=True)
        time.sleep(60)

if __name__ == "__main__":
    loop()
