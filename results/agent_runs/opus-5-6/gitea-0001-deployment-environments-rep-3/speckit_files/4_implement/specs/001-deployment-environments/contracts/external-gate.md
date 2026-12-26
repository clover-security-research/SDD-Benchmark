# Contract: external gate (phase B)

## Request from Gitea

`POST` to the configured URL. Any 2xx response means delivered. Redirects are not followed.

```http
Content-Type: application/json
X-Gitea-Event: deployment_gate
X-Gitea-Delivery: 5b7e...
X-Gitea-Signature-256: sha256=<hex HMAC-SHA256 of the body, using the gate's secret>
```

```json
{
  "delivery_id": "5b7e...",
  "timestamp": "2026-12-25T10:05:00Z",
  "deployment_id": 42,
  "environment": "production",
  "repository": "acme/shop",
  "run_id": 900, "run_url": "https://gitea.example.com/acme/shop/actions/runs/900",
  "job": "deploy", "attempt": 1,
  "sha": "4f1c0f3e", "ref": "refs/heads/main",
  "actor": {"id": 7, "login": "dana"},
  "callback_url": "https://gitea.example.com/-/deployments/callback",
  "callback_token": "gdg_..."
}
```

Receivers should check the signature, and reject old timestamps and repeated delivery IDs. `actor` is `null` without a human requester.

Up to 5 attempts, at 0, 1, 5, 15 and 60 minutes. Retries carry the same token. A manual resend issues a new token and invalidates the old one.

## Callback to Gitea

```http
POST /-/deployments/callback
Authorization: Bearer gdg_...
Content-Type: application/json

{"deployment_id": 42, "decision": "approved"}
```

`decision` is `approved` or `rejected`. The body is limited to 64 KiB.

| Case | Status |
|---|---|
| Accepted | 200 |
| Same decision repeated | 200, nothing changes |
| Different decision after one was accepted | 409, nothing changes |
| Missing, wrong, expired or replaced token; token of another deployment; deployment ended without a gate decision | 403, identical body in every case |
| Valid token, invalid body | 400 |
| Decision could not be recorded | 503, retry later |
| Any other method | 405 |

A token in the query string is ignored. The route has no session, and accepts no other credentials.
