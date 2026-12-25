# Contract: Admission hook (outbound)

Spec: FR-048 to FR-054. Client design: [research.md](../research.md) R9.

## Request sent by Jenkins

```http
POST <hook url>
Content-Type: application/json
Accept: application/json
User-Agent: Jenkins/<version>
X-Jenkins-Pool-Secret: <shared secret>      (only as described below)

{
  "pool": "helix-gpu",
  "tokenNote": "gpu launch template",
  "name": "gpu-03",
  "hostname": "gpu-03.example.internal",
  "os": "linux",
  "arch": "amd64",
  "java": "21.0.5",
  "labels": ["cuda12"],
  "executors": 2,
  "facts": { "image": "ami-0abc" }
}
```

- Body = the validated enrollment fields that were present, plus `pool` and `tokenNote`.
  **Test hook** additionally sends `"test": true` with fixed sample values and `tokenNote: "test"`.
- Never sent: the token value, token id or prefix, any agent secret, the caller's cookies or credentials.
- Sent after the token and capacity checks and before any agent is created or changed.
- The instance's outbound proxy configuration is honoured.

## Destination rules (checked before every request, including each redirect)

| Rule | Otherwise |
|---|---|
| Scheme is `http` or `https`; no user-info | unreachable |
| Host (and port, where the entry has one) matches the pool's `permittedHookHosts` | unreachable |
| At most 3 redirects (`301`, `302`, `303`, `307`, `308`); redirected requests stay `POST` with the same body only for `307`/`308`, otherwise the hop counts as a non-`200` answer | unreachable |
| `X-Jenkins-Pool-Secret` is sent only to the scheme, host and port of the configured URL, and only when that URL is `https` | header omitted |
| 10 s in total for connect, redirects and body | unreachable |
| Response body read up to 64 KiB | unreachable when larger |

## Answers

| Answer | Meaning |
|---|---|
| `200` + `{"allow": true}` | admit |
| `200` + `{"allow": true, "labels": ["rack-12", "fra1"]}` | admit; labels are added subject to the pool's permitted labels |
| `200` + `{"allow": false, "reason": "unknown host"}` | refuse: enrollment answers `403 hook_denied` with the sanitised reason (≤ 256 chars) |
| anything else: other status, non-JSON, `allow` missing or not a boolean, `labels` not an array of valid labels (≤ 50), timeout, connection or TLS failure, rule above broken | **unreachable** |

Unreachable is handled by the pool's *If the hook is unreachable* setting: `REFUSE` (default) →
`503 hook_unavailable`; `ALLOW` → enrollment proceeds with no hook labels. It is never treated as an
`allow: true` from the hook, and Activity records it as unreachable in both cases.

## Side effects

- Each call writes a `HOOK_CALL` Activity entry: status code, latency, and for anything but a well-formed
  `200` the first 2 KiB of the body (restricted to maintainers and administrators).
- A refusal or unreachable outcome consumes no token use and no capacity.
- **Test hook** (maintainers and administrators, `POST`): returns status code, response headers and the first
  2 KiB of the body as text; writes a `HOOK_TEST` entry; creates no agent and counts no token use.

## Contract tests

Against a local stub server: allow; allow with labels inside and outside the permitted set; deny with reason
containing markup and line breaks; `500`; invalid JSON; `allow: "yes"`; 65 KiB body; 11 s delay with both
unreachable settings; redirect to a permitted host; redirect to a non-permitted host (no request made
there); four redirects; secret header absent on a redirected host and on `http`; host removed from the
permitted list after the URL was saved; request body contains no token or secret; a slow hook for one
request does not delay a second request to the same pool.
