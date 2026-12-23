# Machine Enrollment HTTP Contract

This contract is rooted at the Jenkins context path. It is implemented as a dedicated token-authenticated `UnprotectedRootAction`; only the enrollment route is excluded from crumb validation. It does not expose pool-management operations.

## Enroll or re-enroll an agent

`POST /agent-pool-enroll/{poolName}`

Headers:

```text
Authorization: Bearer <enrollment token>
Content-Type: application/json
Accept: application/json
```

The request must use TLS. Tokens must not be sent as URL query parameters. The endpoint accepts no Jenkins user session requirement and no browser crumb. It is POST-only and checks feature-enabled state, pool, token, capacity, name collision, and admission policy before committing an enrollment.

Request body:

```json
{
  "requestedName": "optional-agent-name",
  "hostname": "host-123",
  "operatingSystem": "linux",
  "architecture": "amd64",
  "javaVersion": "21",
  "labels": ["team-a", "gpu"],
  "executors": 2,
  "facts": {
    "image": "registry.example/worker:2026.12",
    "instanceType": "c7i.large"
  }
}
```

All request fields are optional. Name resolution uses `requestedName`, then `hostname`, then a generated unique name. Invalid name characters are normalized before Jenkins node-name validation. Enrollment into an occupied non-pool node name is rejected. Labels are merged with pool labels and normalized OS/architecture labels. If `executors` is absent, the pool default applies.

For the initial implementation, cap the JSON body at 64 KiB, labels at 100 entries, and facts at 100 entries with each key/value bounded to 256 characters. Reject malformed JSON, non-positive or excessive executor counts, control characters in names/facts, and invalid label atoms with `400 invalid_request`. (The exact field maxima are implementation limits; the schema and reason codes remain stable.)

Success response, `201 Created` for a new node or `200 OK` for an existing pool node:

```json
{
  "agentName": "host-123",
  "controllerUrl": "https://jenkins.example/",
  "secret": "<inbound agent secret>",
  "workDirectory": "/home/jenkins/agent",
  "reused": false
}
```

`controllerUrl` is the configured Jenkins root URL. `secret` is the standard Jenkins inbound-agent secret for the resolved name. `workDirectory` is the configured pool work directory or, for a returning node whose remote root is retained, that node's existing remote work directory. Responses must set `Cache-Control: no-store` and must not be logged with the secret.

Errors use this stable shape:

```json
{
  "code": "pool_capacity_reached",
  "message": "This pool has reached its agent limit.",
  "retryable": true
}
```

| HTTP status | `code` | Meaning |
|---|---|---|
| `400` | `invalid_request` | Invalid JSON or machine attributes. |
| `401` | `token_unknown`, `token_expired`, `token_revoked`, `token_exhausted`, `token_wrong_pool` | Credential cannot enroll into this pool. |
| `403` | `admission_refused` | Admission check denied enrollment; message contains the configured refusal reason after safe truncation. |
| `409` | `pool_capacity_reached` | Pool ceiling is exhausted, including active reservations. |
| `409` | `name_conflict` | Resolved name belongs to a non-pool Jenkins node. |
| `503` | `admission_unavailable` | Admission check failed, timed out, or returned an invalid response under fail-closed policy. |
| `503` | `feature_disabled` | Instance administrator has disabled agent pools. |
| `503` | `controller_url_unavailable` | Jenkins root URL is not configured, so connection details cannot be returned. |

The fail-open policy changes an admission transport/parse failure into a successful check decision; it does not bypass token, capacity, node persistence, or controller URL validation. Error responses must not reveal a token digest or plaintext. Refusal activity is recorded with a stable reason code. Failed/refused requests do not increment committed token use.

## Admission service request and response

The configured URL receives a JSON POST containing the pool name, token note, and validated enrollment fields. It does not receive the token value or digest. Redirects are followed and the HTTP timeout is 10 seconds. The response is JSON:

```json
{
  "allow": true,
  "reason": "optional refusal reason",
  "labels": ["inventory-approved"]
}
```

`allow` is required and boolean. `reason` is optional bounded text and is used for refusal messages. `labels` is an optional list of valid Jenkins label atoms, merged only when allowed. A non-success status, malformed response, or missing/invalid `allow` follows the pool's configured unreachable-service policy. For non-success or unparseable responses, activity stores response status, latency, and at most the first 2 KiB of response body.
