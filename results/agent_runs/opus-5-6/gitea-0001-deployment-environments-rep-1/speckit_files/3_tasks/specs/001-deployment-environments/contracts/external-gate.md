# Contract: External Gate [1.29]

## Request from Gitea

`POST` to the configured `http(s)` address when a deployment is held.

| Header | Value |
|---|---|
| `Content-Type` | `application/json` |
| `X-Gitea-Event` | `deployment_gate` |
| `X-Gitea-Delivery` | UUID, new for each delivery |
| `X-Gitea-Signature` | HMAC-SHA256 of the body in hex, using the environment's gate secret |

```json
{
  "deployment_id": 91,
  "environment": "production",
  "repository": {"id": 1, "full_name": "o/r"},
  "run": {"id": 44, "number": 17, "attempt": 1, "html_url": ""},
  "job": {"id": 501, "name": "deploy"},
  "sha": "ffac537e",
  "ref": "refs/heads/main",
  "initiators": [{"id": 5, "login": "dana"}],
  "review_url": "",
  "callback_url": "https://gitea.example.com/api/v1/actions/deployment_gate/callback",
  "callback_token": "<43 characters>",
  "expires_at": ""
}
```

No environment secret or variable is included.

## Delivery

- Any `2xx` answer counts as delivered. The response body is ignored and never shown.
- Redirects are not followed.
- The address must pass the webhook outbound policy when saved and at each connection.
- Attempts at 0, 1, 6, 36 and 156 minutes. Then the deployment shows "delivery failed", and an admin can resend.
- Retries use the same token. Resending by an admin replaces it.

## Callback

`POST /api/v1/actions/deployment_gate/callback`

| Header | Value |
|---|---|
| `X-Gitea-Deployment-Token` | the token |

```json
{"deployment_id": 91, "environment": "production", "state": "approved", "comment": "CHG-1234"}
```

| Case | Answer |
|---|---|
| Accepted | `204` |
| Unknown, used or expired token, or mismatched deployment or environment | `404`, always the same body |
| Malformed body, or `state` not `approved` or `rejected`, with a valid token | `422`; the token stays usable |

- Only `POST` exists. A token in the query string is ignored.
- The token is used up by the first accepted decision, and ends with the deployment.
- `approved` satisfies only the gate rule. `rejected` ends the deployment as failed.
- A refused callback is recorded only if its token or `deployment_id` belongs to a known deployment. The entry never contains the token.
- Protection against guessing comes from the 256-bit token, since Gitea has no general request limiter.
