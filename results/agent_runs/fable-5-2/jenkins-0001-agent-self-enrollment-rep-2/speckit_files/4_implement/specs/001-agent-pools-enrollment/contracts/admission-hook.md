# Contract: Admission hook

Covers FR-040 to FR-047. The controller is the client; the team's service is the server.

## When it is called

Once per enrollment that has passed the token and capacity checks, and once per *Test hook* action. Never for a
hook address whose origin is not in the pool's permitted hook destinations at the moment of the call.

## Request

```text
POST <hook address>
Content-Type: application/json
Accept: application/json
User-Agent: Jenkins/<version>
Authorization: Bearer <shared secret>      # only if a secret is set, the address is https,
                                           # and the request goes to the configured origin
```

```json
{
  "pool": "gpu-prod",
  "tokenNote": "autoscaling group A",
  "test": false,
  "sourceAddress": "10.2.3.4",
  "request": {
    "name": "gpu-node-17",
    "hostname": "ip-10-2-3-4",
    "os": "linux",
    "arch": "amd64",
    "javaVersion": "21.0.5",
    "labels": ["cuda12"],
    "executors": 2,
    "facts": { "image": "ami-0abc" }
  }
}
```

- `request` holds the machine's enrollment details after size checks and control-character removal.
- `test` is `true` for *Test hook*, with sample values.
- The token value, token prefix and any hash of it are never sent.

## Response

A decision is accepted only when the final status is `200` and the body (first 64 KB) is a JSON object:

```json
{ "allow": true, "reason": "optional text", "labels": ["rack-12", "eu-west"] }
```

| Member | Type | Use |
|---|---|---|
| `allow` | boolean, required | `false` refuses the enrollment with `403 hook_denied` |
| `reason` | string, optional | returned to the machine and recorded; plain text, first 500 chars |
| `labels` | array of strings, optional | added to the agent only where well-formed and within the pool's permitted labels; others are ignored and recorded |

## Rules the controller applies

| Situation | Outcome |
|---|---|
| Connection or TLS failure, or no complete answer within 10 s in total | pool setting: refuse (`503 hook_unavailable`, default) or allow |
| Status other than `200`, body not a decision, body longer than 64 KB | refuse (`503 hook_invalid_response`), whatever the setting |
| Redirect to an origin in the permitted destinations | followed, at most 3 times; secret sent only as stated above |
| Redirect anywhere else, or a fourth redirect | not followed; treated as no well-formed decision |
| Hook address no longer within permitted destinations | no request is sent; treated as no well-formed decision |

Refusals by the hook consume no token use.

## Test hook

Maintainers only; a deliberate `POST` with the standard forgery protection. Uses the saved hook and the rules
above. The person who triggered it is shown the status, up to 30 response headers and the first 4 KB of the
body, as plain text. The call is recorded in the Activity as a hook call.
