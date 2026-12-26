# Contract: External check service

What Gitea sends to a registered check URL and what it accepts back.

## Request

```text
POST <check url>
Content-Type: application/json
User-Agent: Gitea
X-Gitea-Event: ruleset_check
X-Gitea-Delivery: <uuid>
X-Gitea-Signature: <hex HMAC-SHA256 of the raw body, keyed with the shared secret>
```

```json
{
  "check": "policy-gate",
  "test": false,
  "repository": {"id": 44, "full_name": "acme/shop-api", "html_url": "https://gitea.example.com/acme/shop-api"},
  "ref": "refs/heads/feature/login",
  "before": "…",
  "after": "…",
  "pull_request": {"number": 17, "base": "main", "html_url": "…"},
  "pusher": {"id": 31, "login": "dana"}
}
```

- `pull_request` is `null` for a direct push to a targeted ref.
- **Test connection** sends the same shape with `"test": true` and placeholder commits; its answer is shown to the person testing and not recorded.
- Sent on every push to a ref targeted by a ruleset that requires the check, and on every head update of a pull request into such a branch.
- The request contains no file content and no credentials other than the signature.

## Response

Any `2xx` with a JSON body:

```json
{"state": "success", "description": "All policies passed", "target_url": "https://policy.example.com/runs/88"}
```

| Field | Rule |
|---|---|
| `state` | required: `success`, `failure` or `pending` |
| `description` | optional, shown as plain text, cut at 255 characters |
| `target_url` | optional, kept only if it is an absolute `http` or `https` URL |

A service that answers `pending` reports the final verdict by answering a later request; an admin can trigger one with **Re-run**.

## Delivery rules

| Situation | Recorded as |
|---|---|
| `2xx` with valid body | the given `state` |
| non-`2xx`, body not valid JSON, unknown `state` | `failure` |
| no answer within the timeout (default 10 s), after 3 retries | `failure` |
| destination not allowed by the instance outbound-request policy (initial URL or any redirect hop) | `failure`, "destination is not allowed" |
| more than 5 redirects, or a redirect to a non-http(s) scheme | `failure` |

- At most 1 KB of a failed response is kept and shown only to people who can manage the check. Other readers see the HTTP status code and a generic reason.
- The verdict appears on the commit as status `ruleset/<check name>`. That namespace cannot be written through the commit-status API or by workflows.
- Destinations follow `[security] EGRESS_MODE`, `ALLOWED_HOST_LIST` and the instance proxy settings; external checks have no allow-list of their own.
