#!/usr/bin/env python3
"""Tesla Fleet API energy client; no third-party dependencies."""
import argparse
import json
import math
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HOSTS = {r: f"https://fleet-api.prd.{r}.vn.cloud.tesla.com" for r in ("na", "eu", "cn")}


def request(region, method, path, query=None, payload=None):
    token = os.environ.get("TESLA_ACCESS_TOKEN")
    if not token and os.environ.get("TESLA_TOKEN_FILE"):
        token = Path(os.environ["TESLA_TOKEN_FILE"]).expanduser().read_text().strip()
        if token.startswith("{"):
            token = json.loads(token).get("access_token", "")
    if not token or any(c in token for c in "\r\n"):
        raise ValueError("Set TESLA_ACCESS_TOKEN or TESLA_TOKEN_FILE to a valid access token; see README.")
    url = HOSTS[region] + path
    if query:
        url += "?" + urllib.parse.urlencode({k: v for k, v in query.items() if v is not None})
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={"Authorization": "Bearer " + token, "Content-Type": "application/json", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        # Do not echo server-provided content, which may contain sensitive information.
        raise RuntimeError(f"Tesla API returned HTTP {exc.code}; check token, permissions, region, site and API limits.") from None
    except urllib.error.URLError:
        raise RuntimeError("Could not connect to Tesla Fleet API.") from None


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--region", choices=HOSTS, default=os.environ.get("TESLA_REGION", "na"))
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("sites")
    for name in ("status", "site-info", "site-status", "backup-time", "tariff"):
        s = sub.add_parser(name)
        s.add_argument("--site-id", required=True)
    s = sub.add_parser("history")
    s.add_argument("--site-id", required=True)
    s.add_argument("--kind", choices=("energy", "backup"), default="energy")
    s.add_argument("--period", choices=("day", "week", "month", "year", "lifetime"), required=True)
    s.add_argument("--start-date", required=True, help="ISO 8601 timestamp with offset")
    s.add_argument("--end-date", required=True, help="ISO 8601 timestamp with offset")
    s.add_argument("--time-zone", required=True, help="IANA site timezone, e.g. America/New_York")
    for name in ("set-reserve", "set-mode", "storm-mode"):
        s = sub.add_parser(name)
        s.add_argument("--site-id", required=True)
        s.add_argument("--execute", action="store_true", help="Actually send the requested change")
        if name == "set-reserve":
            s.add_argument("--percent", required=True, type=float)
        elif name == "set-mode":
            s.add_argument("--mode", required=True, choices=("self_consumption", "autonomous"))
        else:
            s.add_argument("--enabled", required=True, choices=("true", "false"))
    return p


def run(args):
    if args.region not in HOSTS:
        raise ValueError("TESLA_REGION must be na, eu or cn")
    if args.command == "sites":
        return request(args.region, "GET", "/api/1/products")
    if not re.fullmatch(r"[0-9]+", args.site_id):
        raise ValueError("site ID must contain digits only")
    base = f"/api/1/energy_sites/{args.site_id}/"
    reads = {"status": "live_status", "site-info": "site_info", "site-status": "site_status", "backup-time": "backup_time_remaining", "tariff": "tariff_rate"}
    if args.command in reads:
        return request(args.region, "GET", base + reads[args.command])
    if args.command == "history":
        return request(args.region, "GET", base + "calendar_history", {"kind": args.kind, "period": args.period, "start_date": args.start_date, "end_date": args.end_date, "time_zone": args.time_zone})
    if args.command == "set-reserve":
        if not math.isfinite(args.percent) or not 0 <= args.percent <= 100:
            raise ValueError("reserve percentage must be between 0 and 100")
        endpoint, payload = "backup", {"backup_reserve_percent": args.percent}
    elif args.command == "set-mode":
        endpoint, payload = "operation", {"default_real_mode": args.mode}
    else:
        endpoint, payload = "storm_mode", {"enabled": args.enabled == "true"}
    if not args.execute:
        return {"dry_run": True, "site_id": args.site_id, "endpoint": endpoint, "payload": payload}
    return request(args.region, "POST", base + endpoint, payload=payload)


def main():
    try:
        result = run(parser().parse_args())
        print(json.dumps(result, indent=2, ensure_ascii=False))
        if isinstance(result, dict) and (result.get("error") or (isinstance(result.get("response"), dict) and result["response"].get("result") is False)):
            return 1
        return 0
    except (ValueError, OSError, RuntimeError, json.JSONDecodeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
