# Contract: External check request/response

Gitea → check service. Sent on every branch push to a ref targeted by a non-disabled ruleset that
requires `ruleset/<name>`, on pull request open and head update (target = base branch), and by **Test
connection**.

## Request

`POST <check URL>` with `Content-Type: application/json`, User-Agent `Gitea`, timeout = check timeout
(default `[rulesets] EXTERNAL_CHECK_TIMEOUT` = 10 s).

Headers:

| Header | Value |
|---|---|
| `X-Gitea-Event` | `ruleset_check` (`ruleset_check_test` for Test connection) |
| `X-Gitea-Delivery` | random UUID per attempt group |
| `X-Gitea-Signature` | hex HMAC-SHA256 of the raw body with the shared secret (same as webhooks) |
| `X-Hub-Signature-256` | `sha256=<same hex>` |

Body:

```json
{
  "check": "policy-gate",
  "repository": { "id": 5, "full_name": "acme/payments-api", "html_url": "https://gitea.example/acme/payments-api" },
  "ref": "refs/heads/main",
  "before": "<sha or empty>",
  "after": "<sha>",
  "pull_request": { "number": 42, "html_url": "…", "base_ref": "refs/heads/main", "head_ref": "refs/heads/feature" },
  "sender": { "login": "bob" }
}
```

`pull_request` is omitted for pushes; Test connection sends a sample with the repository's default branch.

## Response

HTTP 2xx with JSON:

```json
{ "state": "success" | "failure" | "pending", "description": "optional, ≤ 255 chars", "target_url": "optional http(s) URL" }
```

Mapping to commit status `ruleset/<name>` on `after`:

| Response | Status |
|---|---|
| 2xx + valid body | `state`, `description`, `target_url` |
| non-2xx, invalid JSON, unknown `state`, network error, timeout — after 3 retries (2 s, 4 s, 8 s backoff) | `failure`, description = first 1 KB of the last response body (or the error text) |
| before the first attempt | `pending` ("Waiting for external check") |

## Network rules

- Every connection (initial and each of up to 5 redirects) is checked against `[webhook]
  ALLOWED_HOST_LIST` and `[security] EGRESS_MODE` (`modules/egress`), at save, test and dispatch.
  Refused: `host not allowed by instance configuration`; nothing is sent.
- `[webhook] SKIP_TLS_VERIFY` and webhook proxy settings apply.
- Test connection returns `status_code` and the first 4 KB of the body, only to users who can manage
  the check.
