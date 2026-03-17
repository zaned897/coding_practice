#!/usr/bin/env python3
"""
Cloudflare/Selective-Connectivity Diagnostic

What it does (Windows/Linux/macOS, stdlib only):
- Resolves each domain with multiple public DNS servers (8.8.8.8, 9.9.9.9, 1.1.1.1)
- Gathers ALL A/AAAA records returned (deduped); tags the DNS server that produced each
- For every IP:
  * ping (ICMP) quick probe
  * traceroute / tracert (numeric, shorter waits)
  * TCP connect to 80 and 443
  * HTTP HEAD on port 80 with Host header
  * HTTPS HEAD on port 443 with SNI + Host header
- Prints a compact summary table and saves a full JSON report

Usage examples:
  python cf_connectivity_diag.py es.ultimate-guitar.com cloudflare.com google.com
  python cf_connectivity_diag.py --dns 8.8.8.8,9.9.9.9 --max-hops 20 --timeout 8 es.ultimate-guitar.com

Outputs:
  - Console summary table per domain
  - JSON file: diag_<timestamp>.json with all details

Notes:
  - ICMP (ping) may be blocked by some networks/hosts; failure there is not definitive.
  - Traceroute may take time; we default to shorter waits and numeric-only to keep it readable.
  - HTTPS probe ignores certificate validation (diagnostic only) and focuses on handshake/status.
"""

from __future__ import annotations
import argparse
import concurrent.futures as cf
import json
import os
import platform
import re
import shlex
import socket
import ssl
import subprocess
import sys
import time
from datetime import datetime
from typing import Dict, List, Tuple

DEFAULT_DNS = ["8.8.8.8", "9.9.9.9", "1.1.1.1"]

# --------------------------- Helpers ---------------------------

def run(cmd: List[str], timeout: float = 30.0) -> Tuple[int, str, str]:
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        return 124, "", "TIMEOUT"
    except Exception as e:
        return 125, "", f"ERROR: {e}"

IS_WIN = platform.system().lower().startswith("win")

IPV4_RE = re.compile(r"\b(?:(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\.){3}(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\b")
IPV6_RE = re.compile(r"\b([0-9a-fA-F]{0,4}:){2,7}[0-9a-fA-F]{0,4}\b")

# --------------------------- DNS resolve via nslookup ---------------------------

def nslookup(domain: str, server: str, timeout: float = 6.0) -> Dict:
    cmd = ["nslookup", domain, server]
    rc, out, err = run(cmd, timeout=timeout)
    ips_v4 = IPV4_RE.findall(out)
    ips_v6 = IPV6_RE.findall(out)
    # The IPv6 regex with groups yields partials; re-parse lines conservatively
    v6s: List[str] = []
    for ln in out.splitlines():
        for tok in ln.split():
            if ":" in tok and tok.count(":") >= 2:
                tok = tok.strip(",;()[]{}")
                if re.fullmatch(r"[0-9a-fA-F:]+", tok):
                    v6s.append(tok)
    return {
        "server": server,
        "rc": rc,
        "out": out,
        "err": err,
        "ips_v4": sorted(set(ips_v4)),
        "ips_v6": sorted(set(v6s)),
    }

# --------------------------- Network probes ---------------------------

def ping(host: str, count: int = 2, timeout: float = 6.0) -> Dict:
    if IS_WIN:
        cmd = ["ping", host, "-n", str(count), "-w", "2000"]
    else:
        cmd = ["ping", "-c", str(count), "-W", "2", host]
    rc, out, err = run(cmd, timeout=timeout)
    loss = None
    m = re.search(r"(\d+)%\s*loss|perdidos\s*=\s*\d+\s*\((\d+)%\s*perdidos\)", out, re.IGNORECASE)
    if m:
        loss = int(m.group(1) or m.group(2))
    return {"cmd": " ".join(cmd), "rc": rc, "loss_pct": loss, "out": out, "err": err}


def traceroute(host: str, max_hops: int = 20, timeout: float = 60.0) -> Dict:
    if IS_WIN:
        # numeric (-d), 500 ms per hop (/w 500), max hops (-h)
        cmd = ["tracert", "-d", "/w", "500", "-h", str(max_hops), host]
    else:
        cmd = ["traceroute", "-n", "-m", str(max_hops), host]
    rc, out, err = run(cmd, timeout=timeout)
    # Only keep first 20 lines to avoid huge console spam
    short = "\n".join(out.splitlines()[:20])
    return {"cmd": " ".join(cmd), "rc": rc, "out_first_lines": short, "err": err}


def tcp_connect(ip: str, port: int, timeout: float = 4.0) -> Dict:
    t0 = time.perf_counter()
    try:
        with socket.create_connection((ip, port), timeout=timeout):
            dt = (time.perf_counter() - t0) * 1000
            return {"ok": True, "ms": round(dt, 1)}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def http80_head(host: str, ip: str | None = None, timeout: float = 5.0) -> Dict:
    target = ip or host
    req = f"HEAD / HTTP/1.1\r\nHost: {host}\r\nConnection: close\r\n\r\n"
    out = {"target": target, "status": None, "error": None}
    try:
        with socket.create_connection((target, 80), timeout=timeout) as s:
            s.sendall(req.encode("ascii", "ignore"))
            data = s.recv(2048)
        head = data.decode("iso-8859-1", "ignore").split("\r\n", 1)[0]
        out["status"] = head.strip()
    except Exception as e:
        out["error"] = str(e)
    return out


def https_head(host: str, ip: str | None = None, timeout: float = 6.0) -> Dict:
    target = ip or host
    req = f"HEAD / HTTP/1.1\r\nHost: {host}\r\nUser-Agent: cf-diag\r\nConnection: close\r\n\r\n"
    out = {"target": target, "tls": None, "alpn": None, "status": None, "error": None}
    try:
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        with socket.create_connection((target, 443), timeout=timeout) as raw:
            with ctx.wrap_socket(raw, server_hostname=host) as s:
                out["tls"] = s.version()
                out["alpn"] = s.selected_alpn_protocol()
                s.sendall(req.encode("ascii", "ignore"))
                data = b""
                s.settimeout(timeout)
                while True:
                    chunk = s.recv(2048)
                    if not chunk:
                        break
                    data += chunk
        if data:
            head = data.split(b"\r\n\r\n", 1)[0].decode("iso-8859-1", "ignore").split("\r\n", 1)[0]
            out["status"] = head.strip()
    except Exception as e:
        out["error"] = str(e)
    return out

# --------------------------- Orchestration ---------------------------

def resolve_with_servers(domain: str, servers: List[str]) -> Dict:
    results = []
    for srv in servers:
        results.append(nslookup(domain, srv))
    # collect IPs per family with provenance (which DNS returned them)
    provenance = {}
    ips_v4: List[str] = []
    ips_v6: List[str] = []
    for res in results:
        for ip in res.get("ips_v4", []):
            provenance.setdefault(ip, set()).add(res["server"])
            ips_v4.append(ip)
        for ip in res.get("ips_v6", []):
            provenance.setdefault(ip, set()).add(res["server"])
            ips_v6.append(ip)
    ips_v4 = sorted(set(ips_v4))
    ips_v6 = sorted(set(ips_v6))
    prov = {ip: sorted(list(srcs)) for ip, srcs in provenance.items()}
    return {"by_server": results, "ips_v4": ips_v4, "ips_v6": ips_v6, "provenance": prov}


def diagnose_domain(domain: str, servers: List[str], max_hops: int, timeout: float) -> Dict:
    diag = {"domain": domain, "resolve": resolve_with_servers(domain, servers), "probes": {}}

    # Build IP list (prefer IPv4 first)
    ips = diag["resolve"]["ips_v4"] + diag["resolve"]["ips_v6"]

    def probe_ip(ip: str) -> Tuple[str, Dict]:
        res: Dict = {"ip": ip}
        res["ping"] = ping(ip)
        res["tcp80"] = tcp_connect(ip, 80)
        res["tcp443"] = tcp_connect(ip, 443)
        res["http80"] = http80_head(domain, ip)
        res["https443"] = https_head(domain, ip)
        res["traceroute"] = traceroute(ip, max_hops=max_hops, timeout=max(30.0, timeout))
        return ip, res

    with cf.ThreadPoolExecutor(max_workers=min(8, max(2, len(ips)))) as ex:
        futs = [ex.submit(probe_ip, ip) for ip in ips]
        for f in cf.as_completed(futs):
            ip, data = f.result()
            diag["probes"][ip] = data
    return diag


def print_summary(diags: List[Dict]):
    def ok_symbol(ok: bool | None) -> str:
        if ok is None:
            return "?"
        return "✔" if ok else "✖"

    for d in diags:
        domain = d["domain"]
        print("\n== ", domain, "==")
        ips = list(d["probes"].keys())
        if not ips:
            print("(No IPs resolved)")
            continue
        print("IP".ljust(18), "DNS(by)", "PING", "TCP80", "TCP443", "HTTP80", "HTTPS443", sep=" | ")
        for ip in ips:
            pv = d["resolve"]["provenance"].get(ip, [])
            pr = d["probes"][ip]
            ping_ok = (pr["ping"].get("rc", 1) == 0) and (pr["ping"].get("loss_pct") in (0, 25, 50))
            tcp80_ok = pr["tcp80"].get("ok", False)
            tcp443_ok = pr["tcp443"].get("ok", False)
            http80_ok = pr["http80"].get("status") is not None and pr["http80"].get("error") is None
            https_ok = pr["https443"].get("status") is not None and pr["https443"].get("error") is None
            row = [
                ip.ljust(18),
                ",".join(pv)[:12].ljust(12),
                ok_symbol(ping_ok),
                ok_symbol(tcp80_ok),
                ok_symbol(tcp443_ok),
                ok_symbol(http80_ok),
                ok_symbol(https_ok),
            ]
            print(" | ".join(row))
        # quick hint
        any_https_fail = any(not (d["probes"][ip]["https443"].get("status") and not d["probes"][ip]["https443"].get("error")) for ip in ips)
        if any_https_fail:
            print("  Hint: If many HTTPS ✖ but HTTP80 ✔, suspect MTU/PMTUD or TLS filtering.")


def main():
    ap = argparse.ArgumentParser(description="Selective connectivity diagnostic (Cloudflare/CDN friendly)")
    ap.add_argument("domains", nargs="+", help="Domains to diagnose")
    ap.add_argument("--dns", default=",".join(DEFAULT_DNS), help="Comma-separated DNS servers (default: %(default)s)")
    ap.add_argument("--max-hops", type=int, default=20, help="Traceroute max hops (default: 20)")
    ap.add_argument("--timeout", type=float, default=8.0, help="Per-probe timeout seconds (default: 8)")
    ap.add_argument("--json-out", default=None, help="Write full JSON to this path (default: diag_<ts>.json)")
    args = ap.parse_args()

    dns_servers = [s.strip() for s in args.dns.split(",") if s.strip()]
    diags: List[Dict] = []

    for dom in args.domains:
        print(f"\nResolving and probing: {dom} ...")
        diags.append(diagnose_domain(dom, dns_servers, args.max_hops, args.timeout))

    print_summary(diags)

    ts = datetime.utcnow().strftime("%Y%m%d-%H%M%S")
    out_path = args.json_out or f"diag_{ts}.json"
    try:
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump({
                "platform": platform.platform(),
                "when_utc": ts,
                "dns_servers": dns_servers,
                "results": diags,
            }, f, indent=2)
        print(f"\nFull JSON written to: {out_path}")
    except Exception as e:
        print(f"\n[warn] Could not write JSON: {e}")

if __name__ == "__main__":
    main()
