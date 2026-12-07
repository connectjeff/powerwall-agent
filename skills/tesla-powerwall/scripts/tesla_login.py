#!/usr/bin/env python3
"""Interactive Tesla OAuth: run locally, never send credentials to chat."""
import argparse
import getpass
import json
import os
import secrets
import sys
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path

TOKEN_URL = "https://fleet-auth.prd.vn.cloud.tesla.com/oauth2/v3/token"


def save(path, value):
    path = Path(path).expanduser()
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".tesla-token-")
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(value, f)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def exchange(fields):
    req = urllib.request.Request(TOKEN_URL, data=urllib.parse.urlencode(fields).encode(), headers={"Content-Type": "application/x-www-form-urlencoded", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.load(response)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("login", "refresh"))
    p.add_argument("--token-file", required=True)
    p.add_argument("--client-id", required=True)
    p.add_argument("--region", choices=("na", "eu", "cn"), default="na")
    p.add_argument("--redirect-uri", help="Exact redirect URI registered with Tesla; required for login")
    p.add_argument("--control", action="store_true", help="Request energy settings permission during login")
    a = p.parse_args()
    if a.action == "login" and not a.redirect_uri:
        p.error("login requires --redirect-uri")
    audience = f"https://fleet-api.prd.{a.region}.vn.cloud.tesla.com"
    if a.action == "login":
        state = secrets.token_urlsafe(32)
        scope = "openid offline_access energy_device_data" + (" energy_cmds" if a.control else "")
        url = "https://auth.tesla.com/oauth2/v3/authorize?" + urllib.parse.urlencode({"response_type": "code", "client_id": a.client_id, "redirect_uri": a.redirect_uri, "scope": scope, "state": state})
        print("Open this URL in your browser and sign in to Tesla:\n" + url)
        callback = getpass.getpass("Paste the complete redirected URL here (input hidden): ")
        expected, actual = urllib.parse.urlsplit(a.redirect_uri), urllib.parse.urlsplit(callback)
        if (expected.scheme, expected.netloc, expected.path) != (actual.scheme, actual.netloc, actual.path):
            raise ValueError("Callback URL does not match the registered redirect URI")
        params = urllib.parse.parse_qs(actual.query)
        if params.get("state") != [state] or len(params.get("code", [])) != 1:
            raise ValueError("OAuth callback is missing a valid state or authorization code")
        fields = {"grant_type": "authorization_code", "code": params["code"][0], "redirect_uri": a.redirect_uri}
    else:
        with open(Path(a.token_file).expanduser()) as f:
            old = json.load(f)
        if not old.get("refresh_token"):
            raise ValueError("Token file does not contain a refresh token; log in again")
        fields = {"grant_type": "refresh_token", "refresh_token": old["refresh_token"]}
    fields.update({"client_id": a.client_id, "client_secret": getpass.getpass("Tesla client secret (input hidden): "), "audience": audience})
    result = exchange(fields)
    if not result.get("access_token") or not result.get("refresh_token"):
        raise ValueError("Tesla did not return an access and refresh token; token file was not changed")
    save(a.token_file, result)
    print("Token saved privately. Set TESLA_TOKEN_FILE to this file for the Powerwall client.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, urllib.error.URLError, json.JSONDecodeError) as exc:
        print("Login failed: " + (str(exc) if isinstance(exc, ValueError) else "check your Tesla app, network, and OAuth settings."), file=sys.stderr)
        sys.exit(1)
