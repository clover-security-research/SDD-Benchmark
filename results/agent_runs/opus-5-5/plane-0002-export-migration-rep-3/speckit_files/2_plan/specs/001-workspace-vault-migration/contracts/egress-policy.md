# Contract: Vault Outbound Request (Egress) Policy

Applies to **every** outbound connection Vault makes to user-supplied endpoints: HTTPS destinations, S3, GCS and S3-compatible bucket endpoints, and restore-from-URL (FR-017). The implementation is `plane/utils/vault/egress.py`, which wraps `plane/utils/url_security.py` and `plane/utils/ip_address.py` (research R-09).

## `validate_vault_url(url) -> ValidatedTarget`

The checks run in order, and the first failure raises `VaultEgressError(code)`:

1. Parse with `urllib.parse.urlsplit`. The scheme must be `https`; otherwise `egress_https_required`.
2. `username` and `password` must be absent; otherwise `egress_userinfo_not_allowed`. No fragment is allowed.
3. `port` must be `None` or 443, unless the resolved IP falls in `VAULT_EGRESS_ALLOWED_CIDRS` or the host is in `VAULT_EGRESS_ALLOWED_HOSTS`. Otherwise `egress_port_not_allowed`.
4. The hostname must encode to IDNA, be ≤ 253 characters, and have no trailing-dot tricks (it is normalized). Otherwise `egress_unresolvable`.
5. `resolve_and_validate(hostname, allowed_ips=VAULT_EGRESS_ALLOWED_CIDRS, require_safe=host not in VAULT_EGRESS_ALLOWED_HOSTS)` checks every resolved address with `is_blocked_ip`. **Any** blocked address fails the whole target: `egress_blocked`. If resolution fails: `egress_unresolvable`.
6. Return `(scheme, hostname, port, path, resolved_ips)`.

### Blocked ranges

These are already enforced by `is_blocked_ip`, and the Vault tests assert each one:
- IPv4: `0.0.0.0/8`, `10/8`, `100.64/10` (CGNAT), `127/8`, `169.254/16` (the whole link-local range, including metadata), `172.16/12`, `192.0.0/24`, `192.0.2/24`, `192.168/16`, `198.18/15`, `198.51.100/24`, `203.0.113/24`, `224/4` (multicast), `240/4` (reserved), `255.255.255.255`.
- IPv6: `::/128`, `::1/128`, `fc00::/7` (ULA), `fe80::/10` (link-local), `fec0::/10`, `ff00::/8`, `::ffff:0:0/96` (mapped, with the embedded IPv4 checked too), `64:ff9b::/96` and `64:ff9b:1::/48` (NAT64), `2002::/16` (6to4), `2001::/32` (Teredo), `2001:db8::/32`.
- Any address whose embedded IPv4 is blocked.

Two cases need a test assertion, and a fix in `ip_address.py` if missing: `192.0.0.0/24` and `198.18.0.0/15`. They are classified by `is_private` on Python 3.12, but they must be pinned by the test regardless of interpreter behaviour.

## `vault_fetch(method, url, *, follow_redirects=False, max_redirects=3, stream=True, timeout=(10, 300), **kwargs)`

- Calls `validate_vault_url`, then `pinned_fetch` (or `pinned_fetch_following_redirects`). The connection goes to a **resolved, validated IP literal**, while SNI, `Host` and certificate verification use the original hostname (FR-017d).
- `session.trust_env = False` and explicit `proxies={"http": None, "https": None}` mean ambient proxy settings are ignored (FR-017f).
- **Destinations**: `follow_redirects=False`. Any 3xx response is the failure `destination_redirect_refused` (FR-017e).
- **Restore from URL**: `follow_redirects=True`, at most 3 hops. Every hop re-runs the full `validate_vault_url`, including https-only and no-userinfo. A redirect to a blocked address fails with `egress_blocked`, and no connection is made to it.
- TLS verification is always on (`verify=True`, the certifi bundle). It cannot be configured per destination.

## `stream_to_file_capped(response, dest_path, *, max_bytes, deadline)`

Streams 1 MiB chunks to disk. It aborts with `archive_too_large` once `max_bytes` (default 50 GB) is exceeded, or with `archive_fetch_timeout` after the deadline (default 60 min). A `Content-Length` larger than `max_bytes` is rejected before the body is read. A Celery `time_limit` (65 min) provides the hard stop.

## Bucket destinations

- Requests are signed with `botocore.auth.S3SigV4Auth` (or with SigV4 against `storage.googleapis.com` using GCS HMAC interoperability keys) over a `botocore.awsrequest.AWSRequest`.
- The signed method, URL and headers are then sent with `vault_fetch`.
- `boto3` clients are **never** constructed with a user-supplied `endpoint_url`.
- Operations used: `PutObject` for archives of 5 GiB or less; for larger ones, `CreateMultipartUpload`, `UploadPart` (64 MiB parts), `CompleteMultipartUpload`, and `AbortMultipartUpload` on failure.

## When validation runs (FR-018)

| Moment | Action |
|--------|--------|
| Destination create or update | `validate_vault_url` (resolution only, no connection). Result stored in `last_validated_at` / `last_validation_error` |
| Start of every push | `validate_vault_url` again, then the pinned connection to the address just validated |
| Restore-from-URL request | `validate_vault_url` (returns 400 on failure) |
| Restore-from-URL fetch in worker | `vault_fetch` with per-hop validation |

## Operator allow-list (FR-019)

- `VAULT_EGRESS_ALLOWED_CIDRS` (comma-separated CIDRs) and `VAULT_EGRESS_ALLOWED_HOSTS` (comma-separated hostnames) are parsed in `plane/settings/common.py` the same way as `WEBHOOK_ALLOWED_IPS`. Both are empty by default.
- They are separate from the webhook allow-lists, so allowing a webhook target never opens a Vault egress target.
- They are not stored in the DB and not exposed through any API.
- Allowed hosts still get DNS pinning.

## Logging

Egress failures log the code, the host and the resolved-IP *class* (for example `private`). They never log the full URL query string, headers, or credentials.
