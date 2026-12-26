# Contract: Admission hook

Implemented by a team-run service; called by the controller. Covers FR-036–FR-042, FR-052.

## Call

```http
POST {hook-url}
Content-Type: application/json
User-Agent: Jenkins-AgentPools
Authorization: Bearer {shared-secret}      (only when a shared secret is configured)
X-Jenkins-Agent-Pools-Test: true           (only for Test hook)
```

```json
{
  "pool": "helix-gpu",
  "tokenNote": "asg launch template",
  "test": false,
  "request": {
    "name": "build-17",
    "hostname": "build-17.internal",
    "os": "linux",
    "arch": "amd64",
    "java": "21.0.5",
    "labels": ["cuda12"],
    "executors": 2,
    "facts": { "image": "gpu-2026-12" }
  },
  "resolvedName": "build-17",
  "sourceAddress": "10.2.3.4"
}
```

- The enrollment token's value is never sent.
- Called once per enrollment that has passed the token, validity and capacity checks; never for requests without a valid token.
- One overall deadline of 10 seconds.
- Sent through the instance's outbound proxy when one applies to the host.

## Expected answer

`200` with a JSON body ≤ 64 KB:

```json
{ "allow": true, "labels": ["rack-b12"] }
```

```json
{ "allow": false, "reason": "host not in inventory" }
```

| Answer | Result |
|--------|--------|
| `allow: true` | enrollment continues; `labels` (optional, ≤ 32, each a valid label) are added only where the pool accepts them and the label rules allow; others are recorded as left off |
| `allow: false` | enrollment refused with `403`; `reason` (truncated to 256 chars, plain text) is returned to the machine and recorded |
| anything else — timeout, connection or TLS failure, non-`200` status, body not JSON, `allow` missing or not boolean, body too large, disallowed redirect, disallowed destination | **unreachable**: pool setting decides — *refuse* → `503` to the machine; *allow* → enrolled without hook labels, Activity records the bypass |

## Destination and redirect rules

Applied when the setting is saved, on Test hook, on every call and on every redirect hop, to the addresses the host name resolves to at that moment; the connection is made to the address that was checked.

- Scheme `http` or `https`; no user-info in the URL.
- Refused destinations: the controller itself (any local interface address, or the address of its configured URL), loopback, unspecified, link-local, multicast, and instance-metadata service addresses. Private network addresses are allowed.
- Redirects: followed only to the same host and port, never from `https` to `http`, at most 3 hops. Any other redirect makes the call unreachable. The body and shared secret are never sent to a different host.

## Test hook

Explicit action for people who may edit the pool's hook (`POST`, crumb-protected; never triggered by `GET`). Sends the body above with `"test": true`, sample values and the header shown. Displays to that person only: status, response headers, first 2 KB of the body — all as plain text. Does not enroll anything and writes one `HOOK_CALL` Activity entry.

## What is recorded

`HOOK_CALL` Activity entries carry status and duration for every call. For unreachable outcomes the first 2 KB of the response body is kept and is visible to the pool's maintainers and administrators only. The shared secret is never recorded or displayed.
