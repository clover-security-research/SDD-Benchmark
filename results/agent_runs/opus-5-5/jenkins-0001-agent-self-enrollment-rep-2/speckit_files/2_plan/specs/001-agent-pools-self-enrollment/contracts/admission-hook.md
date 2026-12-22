# Contract: Admission Hook (outbound call)

**Requirements**: FR-022, FR-034 – FR-039 | **Implemented by**: `jenkins.agentpools.AdmissionHookClient`

The hook is a service run by the pool's team (e.g. the asset inventory). Jenkins is the HTTP **client**.

## Request

```http
POST {hook.url}
Content-Type: application/json
Accept: application/json
User-Agent: Jenkins/{version} agent-pools
X-Jenkins-Agent-Pool: {pool}
X-Jenkins-Enrollment-Signature: sha256={hex HMAC-SHA256(secret, body)}   (only if a secret is set, only to the configured origin)
```

```json
{
  "pool": "arcadia-linux",
  "tokenNote": "asg-eu-west-1",
  "sourceAddress": "10.4.17.22",
  "name": "ok-1",
  "hostname": "ok-1",
  "os": "linux",
  "arch": "amd64",
  "javaVersion": "21.0.5",
  "labels": ["docker"],
  "executors": 1,
  "facts": { "image": "ami-0abc123" },
  "test": false
}
```

`test: true` for *Test hook* (FR-039), which sends a fixed sample (`name: "sample-agent"`, `hostname: "sample-agent"`, `os: "linux"`, `arch: "amd64"`).

*Decision*: the shared secret is sent as an HMAC signature of the body rather than as a raw header value, so a logged request does not leak the secret; the receiver recomputes it. Recorded in plan.md.

## Response

`200 OK`, `Content-Type: application/json`, body ≤ 64 KB:

```json
{ "allow": true, "reason": "known asset", "labels": ["rack-b4"] }
```

| Field | Type | Rules |
|---|---|---|
| `allow` | boolean | required |
| `reason` | string | optional, ≤ 256 chars, shown to the machine on deny (403) and in Activity |
| `labels` | array of strings | optional, ≤ 50; invalid or protected atoms are dropped and recorded (`LABELS_DROPPED`) |

Anything else — non-200 status, missing/invalid `allow`, body not JSON, body > 64 KB, timeout, connection error, redirect to a non-allowed host, > 3 redirects — is **unreachable** and handled per `onUnreachable` (`REFUSE` → 503 `hook_unavailable`; `ALLOW` → enroll without hook labels).

## Transport rules

- Total deadline 10 s including all redirects (FR-036).
- Redirects (301/302/303/307/308) followed manually, at most 3; every hop's host must match `allowedHookDestinations` *at call time* — except for pools whose hook was saved by an administrator: the configured host itself is always allowed, but redirect hops must still match the list (FR-035). *Decision*: administrator-configured destinations are trusted for the first hop only.
- The signature header is only sent when the hop's scheme, host and port equal the configured URL's (FR-036).
- 303 → `GET` without body is treated as unreachable (a hook must answer the POST).
- Controller proxy settings apply (`ProxyConfiguration.newHttpClientBuilder()`), including no-proxy hosts.
- Executed on the bounded hook executor; never while holding the enrollment lock.

## Test hook response (UI / `POST …/testHook`)

Shown only to maintainers/administrators:

```json
{ "status": 200, "latencyMs": 84, "headers": { "content-type": ["application/json"] },
  "body": "{\"allow\":true,…}  (first 2 KB)", "interpretation": "allow", "error": null }
```

Response headers `Set-Cookie`/`Authorization`-like headers are shown as-is (they come from the team's own service); the body is shown as escaped text.
