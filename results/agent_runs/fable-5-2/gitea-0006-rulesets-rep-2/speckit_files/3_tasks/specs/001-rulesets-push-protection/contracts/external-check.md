# Contract: External check service

What Gitea sends to a registered external check and what it expects back.

## Request

`POST <check URL>` with `Content-Type: application/json`.

| Header | Value |
|---|---|
| `X-Gitea-Event` | `ruleset_check` (`ruleset_check_test` for *Test connection*) |
| `X-Gitea-Delivery` | Unique ID of this delivery; identical across retries |
| `X-Gitea-Signature` | Hex HMAC-SHA256 of the raw body with the shared secret (same scheme as webhooks) |

```json
{
  "check": "policy-gate",
  "delivery": "0d9c…",
  "sent_at": "2026-12-25T10:00:00Z",
  "repository": {"id": 31, "full_name": "acme/shop", "html_url": "https://gitea.example.com/acme/shop"},
  "ref": "refs/heads/feature-x",
  "before": "…",
  "after": "…",
  "pull_request": {"number": 14, "base": "main", "head_sha": "…"},
  "pusher": {"id": 42, "login": "dana"}
}
```

`pull_request` is `null` for pushes that are not pull request updates. *Test connection* sends the same shape with sample values.

## When it is sent

- On every push to a ref targeted by a ruleset (Active or Evaluate) that requires the check.
- On every head update of a pull request whose base branch is targeted by such a ruleset, including when the pull request is opened.

## Response

| Response | Recorded state |
|---|---|
| HTTP 2xx with body `{"status": "success"}` | `success` |
| HTTP 2xx with body `{"status": "failure", "description": "…"}` | `failure` |
| Any other status, an unreadable or oversized body, any other `status` value | `failure` |
| No answer within the timeout, after 3 retries | `failure` |

- Timeout: the check's own value or `[rulesets] EXTERNAL_CHECK_TIMEOUT` (default 10 s).
- Retries happen on connection errors, timeouts and HTTP 5xx.
- Until an answer is recorded the status is `pending`, which does not satisfy the requirement.
- The result is published as commit status `ruleset/<check name>` on the `after` commit. Repository admins can see the first 1 KB of a failing response; other readers see the failure and the HTTP status.

## Destinations

- Only `http` and `https` URLs.
- Every connection, including each redirect hop (at most 5), must be allowed by the instance's outbound-request policy for webhooks (`[security] EGRESS_MODE`, `[security] ALLOWED_HOST_LIST`). Loopback, link-local, private and other non-public addresses need an allow entry set by the instance operator.
- A destination that is not allowed is reported as such on save, on *Test connection* and in the run result; no request is sent to it.
- Where the instance sends webhooks through a proxy, the proxy must restrict destinations.
