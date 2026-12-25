# Contract: Admission Hook (outbound)

**Owner**: `jenkins.pools.AdmissionHookClient` | **Spec**: FR-031 to FR-036, US5, Assumptions (redirects)

Jenkins calls the hook only when the pool has an admission hook configured. The hook is an external decision service run by the team (asset inventory, CMDB, approval bot).

## Request

```text
POST {hook-url}
Content-Type: application/json
Accept: application/json
Authorization: Bearer {shared-secret}        (only when a shared secret is configured)
User-Agent: Jenkins-AgentPools/1
```

```json
{
  "pool": "helix-gpu",
  "tokenNote": "helix-gpu boot image",
  "request": {
    "name": "build-17",
    "hostName": "build-17.example.internal",
    "os": "linux",
    "arch": "amd64",
    "javaVersion": "21.0.4",
    "labels": ["docker"],
    "executors": 4,
    "facts": { "image": "ci-base-2026.12" }
  }
}
```

- The enrollment token is **never** sent (FR-032). Only the pool name and the token's note are sent.
- `User-Agent` is generic; no instance or user details are sent (privacy requirement).
- `Test hook` (FR-036) sends a sample request with `"request": {"name": "jenkins-hook-test", "sample": true}` and creates no agent.

## Response

```json
{ "allow": true, "reason": "asset found", "labels": ["rack-4", "dc-east"] }
```

```json
{ "allow": false, "reason": "host not in asset inventory" }
```

| Field | Rule |
|-------|------|
| `allow` | Required boolean. |
| `reason` | Required when `allow` is `false`. Returned to the machine (`403 forbidden`). |
| `labels` | Optional array of strings. Each validated like a request label; invalid entries are dropped and logged in Activity. |

**Validation**: the answer must be a 2xx response with `Content-Type` JSON and a body that parses to the object above. Anything else is "unreachable".

## Timing and redirects

- Overall timeout of **10 seconds**, including redirects (FR-033; Assumptions).
- Redirects are followed (FR-034) up to the HTTP client's limit. The final answer is used (Edge Cases).
- Calls run with no lock held (FR-030).

## Failure handling

| Outcome | Pool setting `unreachableBehaviour` | Result to machine | Activity |
|---------|------------------------------------|-------------------|----------|
| `allow: true` | any | admitted, labels applied | `hook_called` with status and latency |
| `allow: false` | any | `403 forbidden` with `reason` | `enrollment_refused` with reason |
| timeout, connection error, non-2xx, invalid JSON | `REFUSE` (default) | `503 service_unavailable` | `hook_called` with status (if any), latency, and first 2 KB of the body for non-2xx or unparseable answers |
| timeout, connection error, non-2xx, invalid JSON | `ALLOW` | admitted, no hook labels | same as above |

## Test hook (FR-036)

From Settings → **Test hook**, the maintainer sees:
- the HTTP status code,
- the response headers,
- the response body (first 2 KB if non-2xx or unparseable).

No agent is created and no token is consumed. The shared secret is never shown.
