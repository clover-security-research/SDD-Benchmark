"""Access tokens for Google Cloud (Vertex AI) from a service account's key file, without Google's libraries."""
from __future__ import annotations

import base64
import json
import os
import subprocess
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

SCOPE = "https://www.googleapis.com/auth/cloud-platform"
REFRESH_S = 1500  # a token is valid for an hour


def _b64(data: bytes) -> bytes:
    return base64.urlsafe_b64encode(data).rstrip(b"=")


def load_service_account(path: str | Path) -> dict:
    key = json.loads(Path(path).read_text())
    if key.get("type") != "service_account" or not key.get("private_key") or not key.get("project_id"):
        raise ValueError(f"{path} is not a service account key file")
    return key


def access_token(key: dict) -> str:
    """Exchange a self-signed JWT for an access token. The private key goes to openssl through a pipe, never to disk."""
    now = int(time.time())
    header = {"alg": "RS256", "typ": "JWT", "kid": key["private_key_id"]}
    claims = {"iss": key["client_email"], "scope": SCOPE, "aud": key["token_uri"], "iat": now, "exp": now + 3600}
    message = b".".join(_b64(json.dumps(x).encode()) for x in (header, claims))
    read, write = os.pipe()
    try:
        os.write(write, key["private_key"].encode())
        os.close(write)
        signed = subprocess.run(["openssl", "dgst", "-sha256", "-sign", f"/dev/fd/{read}"], input=message, capture_output=True, pass_fds=(read,))
    finally:
        os.close(read)
    if signed.returncode != 0:
        raise ValueError("could not sign with the service account's private key")
    body = urllib.parse.urlencode({"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
                                   "assertion": (message + b"." + _b64(signed.stdout)).decode()}).encode()
    try:
        with urllib.request.urlopen(key["token_uri"], body, timeout=30) as answer:
            return json.load(answer)["access_token"]
    except urllib.error.HTTPError as e:
        raise ValueError(f"Google refused the service account: {e.read().decode(errors='replace')[:300]}") from e


class TokenFile:
    """Keeps a fresh token in <folder>/token until close(); the folder is mounted read-only into an agent's container."""

    def __init__(self, key: dict, folder: Path):
        self.key, self.path, self.stop = key, folder / "token", threading.Event()
        self._write()
        threading.Thread(target=self._refresh, daemon=True).start()

    def _write(self) -> None:
        tmp = self.path.with_suffix(".new")
        tmp.touch(mode=0o600)
        tmp.write_text(access_token(self.key))
        os.replace(tmp, self.path)

    def _refresh(self) -> None:
        wait = REFRESH_S
        while not self.stop.wait(wait):
            try:
                self._write()
                wait = REFRESH_S
            except (ValueError, OSError):
                wait = 60  # the current token is still valid for a while: try again soon

    def close(self) -> None:
        self.stop.set()
