# Contract: Delivery

## Storage (S3-compatible)

Objects are written in this order, under a fixed prefix per job:

```text
<prefix>/zulip-compliance-export-<job id>/bundle.tar.gz
<prefix>/zulip-compliance-export-<job id>/manifest.json
```

- `manifest.json` is the bundle's manifest plus `bundle_sha256` and `bundle_size`. **Its presence means the delivery is complete.**
- The bundle is sent as a multipart upload, so an interrupted upload leaves no visible object. Zulip aborts failed uploads.
- After upload, the size is confirmed with a `HEAD` request, and each part is checked with a SHA-256 checksum where the service supports it.
- Retries write the same keys.

Credentials need `s3:PutObject`, `s3:GetObject` (for `HEAD`) and `s3:AbortMultipartUpload` on the prefix.

## Webhook

```http
POST <configured URL>
Content-Type: application/json
X-Zulip-Compliance-Timestamp: 1798193520
X-Zulip-Compliance-Delivery: 31
X-Zulip-Compliance-Signature: v1=<hex HMAC-SHA256>

{"job_id": 31, "status": "completed", "fetch_url": "https://chat.example.com/api/v1/compliance/exports/31"}
```

The body has only these three fields.

**Verification**: compute HMAC-SHA256 with the signing secret over `<timestamp>.<raw body>`, compare in constant time, and reject timestamps more than 5 minutes old. Each retry has a new timestamp and signature. Receivers should treat a repeated `X-Zulip-Compliance-Delivery` as the same notice.

`fetch_url` requires a compliance token or an operator's credentials. From there, `POST {fetch_url}/download_link` returns a short-lived link.

Any 2xx response is success. Everything else, including any redirect, is a failure and is retried.

## Connection rules

Both types, on every attempt:

1. HTTPS only, with certificate and hostname verification that operators cannot disable.
2. Every address the host resolves to must be allowed. The connection goes to the address that was checked.
3. Refused by default: loopback, private, link-local, shared, multicast, reserved and unspecified ranges, including when embedded in IPv6 addresses.
4. Refused always, even if approved: cloud metadata addresses.
5. Redirects are not followed.
6. Response bodies are discarded and size-limited.

## Error codes

These are all an operator sees. Details are never shown, and the server log records only the code and destination id.

`address_not_allowed`, `connection_failed`, `tls_failed`, `timeout`, `authentication_failed`, `destination_rejected`, `integrity_check_failed`, `destination_removed`, `bundle_unavailable`

To avoid revealing the internal network, an unresolvable host is reported as `address_not_allowed`.
