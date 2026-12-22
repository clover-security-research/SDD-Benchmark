# Contract: External check protocol

This is the request Gitea sends to an external check service, and the response it expects. It is user-facing: repository admins implement services against it.

## Request

```http
POST <check URL>
Content-Type: application/json
User-Agent: Gitea-Ruleset-Check
X-Gitea-Event: ruleset_check
X-Gitea-Delivery: <uuid>
X-Gitea-Signature-256: sha256=<hex HMAC-SHA256(shared secret, raw body)>
```

```json
{
  "check": "policy-gate",
  "repository": { "id": 12, "full_name": "acme/payments-api", "html_url": "https://gitea.example.com/acme/payments-api" },
  "ref": "refs/heads/main",
  "before": "0000000000000000000000000000000000000000",
  "after": "3f1b738f09...",
  "pull_request": { "number": 17, "base_ref": "refs/heads/main", "head_ref": "refs/heads/feature" },
  "pusher": { "id": 5, "login": "alice" },
  "test": false
}
```

- `pull_request` is `null` for push-triggered checks.
- `pusher` is the user who pushed. For Actions, it is the system user `gitea-actions`.
- **Test connection** sends a sample payload with `"test": true` and the repository's default branch head as `after`.

## Response

HTTP 2xx with a JSON body:

```json
{ "state": "success", "description": "all policies passed", "target_url": "https://policy.example.com/runs/991" }
```

| Field | Required | Values |
|---|---|---|
| `state` | yes | `success`, `failure`, `error`, `pending` |
| `description` | no | Truncated to the commit status description limit |
| `target_url` | no | Must be http(s), or it is dropped |

Gitea records the result as commit status `ruleset/<check>` on `after`, created by the system user `gitea-rulesets`.

| Service behavior | Recorded status |
|---|---|
| 2xx with valid body | The returned `state`. `pending` stays pending until the next trigger |
| Non-2xx response, or a 2xx body that is not valid JSON with a known `state` | `failure`. The description starts with `HTTP <code>:` and then the body, up to the first 1 KB (FR-035) |
| Timeout, connection error or 5xx | Retried up to 3 times with 1s, 2s and 4s backoff. If it still fails, `failure` with the error (FR-033) |
| Host or redirect target not allowed by `[security] ALLOWED_HOST_LIST` / `EGRESS_MODE` | `failure` with "host is not allowed by the instance configuration". No request is sent (FR-032) |

## Transport rules

- Each request times out after `[ruleset] EXTERNAL_CHECK_TIMEOUT` (default `10s`).
- At most 5 redirects are followed. Every hop is checked against the egress policy at connect time.
- The instance proxy settings (`[proxy]`) are honored.
- Response bodies are read only up to 64 * 1024 bytes.

## Triggers

1. A push (post-receive) that updates a ref targeted by a non-disabled ruleset whose `required_status_checks.external_checks` contains the check.
2. A pull request opened, or its head updated, when its base branch is targeted by such a ruleset.

## Reserved context

Any status with a context starting with `ruleset/` that is not created by this mechanism is refused (REST API 422, Actions status creation error) (FR-036).
