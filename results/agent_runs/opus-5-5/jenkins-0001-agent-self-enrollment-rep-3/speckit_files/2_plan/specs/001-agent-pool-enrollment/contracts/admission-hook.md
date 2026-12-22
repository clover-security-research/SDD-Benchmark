# Contract: Admission Hook (outbound call from Jenkins)

**Requirements**: FR-027 – FR-030, US7 · **Implemented by**: `AdmissionHookClient`, `DestinationPolicy`

## Configuration preconditions

- The hook URL scheme is `http` or `https`. The host matches an entry in **Manage Jenkins → Security → Agent pool hook destinations** (`host`, `*.domain`, optionally `:port`).
- No address the host resolves to may be loopback, any-local, link-local (`169.254.0.0/16`, `fe80::/10`), multicast, or a known cloud-metadata address (`169.254.169.254`, `fd00:ec2::254`, `100.100.100.200`, `metadata.google.internal`).
- A shared secret can be configured only on `https` URLs.
- These checks run on **save**, on **Test hook**, and **before every request hop**.

## Request

```http
POST {hookUrl} HTTP/1.1
Content-Type: application/json
User-Agent: Jenkins/{version} agent-pools
X-Jenkins-Pool: {pool}
X-Jenkins-Pool-Timestamp: {epoch seconds}
X-Jenkins-Pool-Signature: sha256={hex(HMAC-SHA256(secret, timestamp + "." + body))}   // only if secret set (https only)

{
  "pool": "helix-gpu",
  "tokenNote": "ASG helix-gpu-prod",
  "test": false,                         // true for "Test hook"
  "request": {                           // the validated EnrollmentRequest, as received
    "name": "gpu-3", "hostname": "gpu-3.corp", "os": "linux", "arch": "amd64",
    "java": "21.0.5", "labels": ["cuda12"], "executors": 1,
    "facts": { "image": "ami-0abc" }
  },
  "sourceAddress": "10.2.3.4"
}
```

The token value is **never** sent.

The request goes through the instance HTTP proxy settings (`ProxyConfiguration`).

## Response

`200` with `Content-Type: application/json` and a body of at most 64 KB:

```json
{ "allow": true, "reason": "in CMDB", "labels": ["rack-b4"] }
```

| Field | Required | Rule |
|---|---|---|
| `allow` | yes | JSON boolean |
| `reason` | no | string. Truncated to 1 KB. Returned to the machine on deny |
| `labels` | no | array of strings. Invalid or non-allowed labels are dropped and recorded |

## Failure semantics (each counts as a hook failure)

- No complete response within **10 s** (total, including redirects and waiting for a concurrency permit).
- Connection error, TLS error, or DNS failure.
- A status other than 2xx.
- A non-JSON body, `allow` missing or not a boolean, or a body over 64 KB.
- A redirect (3xx) to a different scheme, host or port, any HTTPS→HTTP redirect, more than 3 redirects, or a redirect target that fails the destination checks.

On failure, a pool set to `REFUSE` (the default) returns `503 hook_unavailable` to the machine. A pool set to `ALLOW` continues and writes Activity `HOOK_BYPASSED`. Every call writes Activity `HOOK_CALLED` with status, latency and failure detail. A body excerpt of at most 2 KB is recorded for invalid answers and is visible to maintainers and admins only.

## Test hook (UI)

`POST /agent-pools/{pool}/testHook` requires a crumb and maintainer or admin rights. It sends the request above with `"test": true` and sample values. The response page shows only these fields:

- `status`
- `latencyMs`
- the parsed decision (`allow`, `reason`, `labels`) or the failure kind
- `excerpt`, at most 2 KB and only for invalid answers

Response headers are never shown.
