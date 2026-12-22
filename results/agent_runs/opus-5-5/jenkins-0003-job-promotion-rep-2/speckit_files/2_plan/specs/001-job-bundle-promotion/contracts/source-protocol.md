# Contract: Linked-controller protocol (target → source)

Covers FR-016, FR-020–FR-024. Rationale: research R-13–R-19.

Base: `<sourceRootUrl>promotion-source/` — `UnprotectedRootAction`. POST endpoints are listed in
`PromotionSourceCrumbExclusion` (path prefix `/promotion-source/` only). They ignore cookies/session authentication and
run as SYSTEM restricted to the trust scope. All outbound calls use `ProxyConfiguration`.

## `GET promotion-source/identity`

Unauthenticated, read-only.

```json
{"protocol": 1, "rootUrl": "https://dev-ci.example/", "fingerprint": "ab:cd:…", "publicKey": "-----BEGIN PUBLIC KEY-----…", "algorithm": "RSA"}
```

`404`/non-JSON ⇒ target falls back to the `X-Instance-Identity` header of `GET <root>/`; neither ⇒ `noIdentity`.

## Signed requests

`POST promotion-source/{tree|pull|handoff-fetch}`, `Content-Type: application/json`,
header `X-Jenkins-Promotion-Signature: <base64 SHA256withRSA over the exact body bytes>`.

```json
{
  "protocol": 1,
  "type": "pull",                          // must equal the endpoint
  "targetFingerprint": "12:34:…",
  "targetRootUrl": "https://prod-ci.example/",
  "destination": "payments",               // target folder full name
  "items": ["payments/settlement-batch"],  // tree: [<folder to list>] ; handoff-fetch: []
  "ticket": null,                          // handoff-fetch only
  "requestId": "7b0c…-uuid",
  "timestamp": "2026-12-13T09:20:11Z"
}
```

Source checks, in order (first failure wins, HTTP 403 unless noted):

| Check | Error code |
|-------|------------|
| body ≤ 64 KB, valid JSON, `protocol` supported | `bad_request` (400) |
| `targetFingerprint` belongs to a TrustedController | `untrusted` |
| controller not revoked | `revoked` |
| signature verifies with stored public key | `bad_signature` |
| `abs(now − timestamp) ≤ 5 min` and `timestamp ≥ source start time` | `clock_skew` (message names clock skew as likely cause) |
| `requestId` not seen | `replayed` |
| `type` matches endpoint | `bad_request` (400) |
| destination + every item covered by one scope rule (R-18) | `out_of_scope` |
| item exists | `not_found` (404) — only reported for in-scope paths |
| handoff ticket valid, unused, unexpired, addressed to this target | `bad_ticket` |

Error body: `{"error": code, "message": text}`. The target shows `out_of_scope` as
"not covered by the trust granted by <link name>".

## Responses

- **tree** — `200 application/json`, signed in header `X-Jenkins-Promotion-Signature`:
  `{"requestId": …, "items": [{"fullName", "name", "kind": "JOB|FOLDER", "hasChildren"}]}` — only items inside scope.
- **pull** — `200 application/vnd.jenkins.bundle+zip`: bundle per [bundle-format.md](./bundle-format.md) exported as
  SYSTEM for the requested items (folders recursively), `exportedBy = "SYSTEM:<targetFingerprint>"`, secrets scheme
  `rsa-oaep-sha256+aes-256-gcm` to the target, integrity `SHA256withRSA` by the source key, `manifest` additionally
  carries `requestId` so a bundle cannot be replayed as the answer to another request.
- **handoff-fetch** — same as pull; the bundle is the one built for the exporting user when the ticket was created
  (secrets only where that user had Item/Configure); ticket is consumed.

The target verifies the response signature against the Source Link's pinned key; key mismatch ⇒ `identityChanged`,
nothing staged.

## Auditing (source)

Every accepted or refused call fires `PromotionListener.onSourceRequest` and logs at INFO
`promotion-source <type> from <trusted name>/<fingerprint> rule=<sourceFolder→targetFolder> items=<n> result=<code>`
(no secrets, no item content).
