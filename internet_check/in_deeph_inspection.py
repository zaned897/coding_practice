import sys, os, json, time, socket, ssl, subprocess, platform
from contextlib import closing

TEST_IPS = ["1.1.1.1", "8.8.8.8"]

def run(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=20)
    except Exception as e:
        return None

def ping(host, count=4):
    is_win = platform.system().lower().startswith("win")
    cmd = ["ping", host, "-n" if is_win else "-c", str(count)]
    res = run(cmd)
    return {"cmd":" ".join(cmd), "rc":res.returncode if res else -1,
            "out":res.stdout if res else "", "err":res.stderr if res else ""}

def tracert(host, max_hops=20):
    is_win = platform.system().lower().startswith("win")
    cmd = ["tracert" if is_win else "traceroute", "-h" if is_win else "-m", str(max_hops), host]
    res = run(cmd)
    return {"cmd":" ".join(cmd), "rc":res.returncode if res else -1,
            "out":res.stdout if res else "", "err":res.stderr if res else ""}

def resolve(domain):
    t0 = time.perf_counter()
    infos = []
    err = None
    try:
        for family in (socket.AF_INET, socket.AF_INET6):
            try:
                for r in socket.getaddrinfo(domain, 443, family, socket.SOCK_STREAM):
                    af, socktype, proto, canonname, sa = r
                    ip = sa[0]
                    infos.append({"family": "IPv4" if af==socket.AF_INET else "IPv6", "ip": ip})
            except socket.gaierror:
                pass
    except Exception as e:
        err = str(e)
    dt = (time.perf_counter()-t0)*1000
    return {"domain":domain, "ms":round(dt,2), "records":infos, "error":err}

def tls_handshake(host, ip=None, timeout=8.0):
    # If ip provided, connect to ip:443 but set SNI to host (to test CDN/SNI/CDN-alias)
    target = ip or host
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE  # we are just probing; not validating chain here
    out = {"target":target, "sni":host, "alpn":None, "tls_version":None, "cipher":None, "cert_subject":None, "error":None}
    try:
        with socket.create_connection((target, 443), timeout=timeout) as raw:
            with ctx.wrap_socket(raw, server_hostname=host) as s:
                out["tls_version"] = s.version()
                out["cipher"] = s.cipher()
                out["alpn"] = s.selected_alpn_protocol()
                cert = s.getpeercert()
                if cert and "subject" in cert:
                    out["cert_subject"] = "/".join("=".join(x) for r in cert["subject"] for x in r)
    except Exception as e:
        out["error"] = str(e)
    return out

def http_head(host, ip=None, timeout=8.0):
    # Minimal HTTP/1.1 HEAD without extra deps; ALPN not controlled here
    target = ip or host
    req = f"HEAD / HTTP/1.1\r\nHost: {host}\r\nUser-Agent: py-net-diag\r\nConnection: close\r\n\r\n"
    out = {"target":target, "host_header":host, "status_line":None, "headers":{}, "error":None}
    try:
        ctx = ssl.create_default_context()
        with socket.create_connection((target, 443), timeout=timeout) as raw:
            with ctx.wrap_socket(raw, server_hostname=host) as s:
                s.sendall(req.encode("ascii", errors="ignore"))
                data = b""
                s.settimeout(timeout)
                while True:
                    chunk = s.recv(4096)
                    if not chunk:
                        break
                    data += chunk
        head = data.split(b"\r\n\r\n", 1)[0].decode("iso-8859-1", errors="replace").split("\r\n")
        if head:
            out["status_line"] = head[0]
            for line in head[1:]:
                if ":" in line:
                    k,v = line.split(":",1)
                    out["headers"][k.strip()] = v.strip()
    except Exception as e:
        out["error"] = str(e)
    return out

def env_proxies():
    keys = [k for k in os.environ.keys() if k.lower() in ("http_proxy","https_proxy","all_proxy","no_proxy")]
    return {k: os.environ.get(k) for k in keys}

def hosts_file_snippet():
    path = r"C:\Windows\System32\drivers\etc\hosts" if platform.system().lower().startswith("win") else "/etc/hosts"
    try:
        with open(path,"r",encoding="utf-8",errors="ignore") as f:
            lines = [ln.strip() for ln in f.readlines() if ln.strip() and not ln.strip().startswith("#")]
        return {"path":path, "non_comment_lines": lines[:50]}  # snippet only
    except Exception as e:
        return {"path":path, "error":str(e)}

def main(domains):
    report = {
        "platform": platform.platform(),
        "proxies": env_proxies(),
        "hosts_file": hosts_file_snippet(),
        "baseline_ping": {ip: ping(ip) for ip in TEST_IPS},
        "gateway_ping": None,
        "dns": {d: resolve(d) for d in domains},
        "traces": {},
        "tls": {"domain":{}, "direct_ip":{}},
        "http_head": {"domain":{}, "direct_ip":{}}
    }

    # try to infer default gateway via route print/ip route (best-effort)
    gw = None
    if platform.system().lower().startswith("win"):
        r = run(["route","print","-4"])
        if r and r.stdout:
            for ln in r.stdout.splitlines():
                if ln.strip().startswith("0.0.0.0"):
                    parts = ln.split()
                    if len(parts)>=3:
                        gw = parts[2]
                        break
    else:
        r = run(["ip","route"])
        if r and r.stdout:
            for ln in r.stdout.splitlines():
                if ln.startswith("default via "):
                    gw = ln.split()[2]; break
    if gw:
        report["gateway"] = gw
        report["gateway_ping"] = ping(gw)

    # traceroute to the first resolved IP per domain (IPv4 preferred)
    for d, res in report["dns"].items():
        ips_v4 = [x["ip"] for x in res["records"] if x["family"]=="IPv4"]
        target = ips_v4[0] if ips_v4 else (res["records"][0]["ip"] if res["records"] else None)
        if target:
            report["traces"][d] = tracert(target)

        # TLS & HEAD tests: domain and direct-IP-with-Host
        report["tls"]["domain"][d] = tls_handshake(d)
        if target:
            report["tls"]["direct_ip"][d] = tls_handshake(d, ip=target)
            report["http_head"]["domain"][d] = http_head(d)
            report["http_head"]["direct_ip"][d] = http_head(d, ip=target)

    print(json.dumps(report, indent=2))

if __name__ == "__main__":
    domains = sys.argv[1:] or ["es.ultimate-guitar.com","google.com","cloudflare.com"]
    main(domains)

