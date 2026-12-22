# Contract: Admission Hook (outbound call from Jenkins)

**Implemented by**: `jenkins.agents.pools.AdmissionHookClient`, `HookUrlGuard`
**Requirements**: FR-033 – FR-038

## Request sent by Jenkins

```http
POST {hookUrl} HTTP/1.1
Content-Type: application/json
User-Agent: Jenkins-AgentPools/<jenkins version>
X-Jenkins-Pool-Secret: <shared secret>        # only if set AND the hop URL is https
X-Jenkins-Pool-Test: true                      # only for "Test hook"

{
  "pool": "helix-gpu",
  "tokenNote": "asg-2026-48",
  "name": "ip-10-4-17-22",
  "hostname": "ip-10-4-17-22",
  "os": "linux",
  "arch": "amd64",
  "java": "21.0.5",
  "labels": ["docker", "cuda12"],
  "executors": 2,
  "facts": { "image": "ami-0abc" },
  "sourceAddress": "10.4.17.22",
  "test": false
}
```
*Test hook* sends a clearly marked sample (`"test": true`, `name`/`hostname` = `jenkins-hook-test`, `tokenNote` = `test`).

## Expected response

`2xx` with JSON:

```json
{ "allow": true, "reason": "optional text", "labels": ["rack-b4"] }
```
- `allow` (boolean, required). `false` → enrollment refused, HTTP 403 to the machine with `reason`.
- `labels` (optional array of strings): filtered by the pool's permitted patterns; dropped ones recorded.
- Body read up to 64 KiB; first 2 KiB retained for diagnostics.

## Failure handling

| Condition | Outcome |
|---|---|
| No answer within 10 s total (incl. redirects) | unreachable |
| Connection error, non-2xx, missing/invalid `allow` | unreachable / unparseable |
| Redirect (301/302/303/307/308) to a target failing URL checks, or > 5 redirects | unreachable; not followed |
| Unreachable with policy REFUSE (default) | 503 `hook_unreachable` |
| Unreachable with policy ALLOW | admitted without hook labels; Activity notes policy use |

## URL checks (on save, on *Test hook*, before every hop)

- Scheme `http` or `https`; no userinfo.
- Host matches an entry of the global permitted hook hosts (exact, or `*.suffix`; optional port).
- All resolved addresses are not loopback, link-local (incl. `169.254.0.0/16`, `fe80::/10`, metadata services),
  any-local/unspecified, or multicast (IPv4-mapped IPv6 forms included).
- A refused URL is never contacted.

## Test hook (UI)

`POST {pool}/testHook` (crumb required, maintainer/admin) → JSON:
```json
{ "status": 200, "latencyMillis": 87, "outcome": "ALLOWED",
  "decision": { "allow": true, "reason": null, "labels": ["rack-b4"] },
  "bodyExcerpt": "{\"allow\":true,...}" }
```
Response headers of the hook are never shown.
