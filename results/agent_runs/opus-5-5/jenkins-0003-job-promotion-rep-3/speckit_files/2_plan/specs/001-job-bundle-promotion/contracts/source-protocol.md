# Contract: Signed Source Protocol (target → source)

Root action: `/promotion-source/` (`UnprotectedRootAction`). Only the `browse` and `pull` paths are exempt from crumbs, via `SourceApiCrumbExclusion`. The protocol version is `1`.

## GET /promotion-source/identity

Unauthenticated. `Content-Type: application/json`, response size < 4 KB.

```json
{ "protocolVersion": 1, "rootUrl": "https://dev-ci.example/",
  "publicKey": "<b64 DER SubjectPublicKeyInfo>", "fingerprint": "AB:CD:…(SHA-256)" }
```

The `X-Instance-Identity` response header must carry the same key. A client that gets any other shape reports `NOT_IDENTITY_PAGE`.

## POST /promotion-source/browse and /promotion-source/pull

Headers:

```text
Content-Type: application/json
X-Jenkins-Promotion-Version: 1
X-Jenkins-Promotion-Signature: <b64 SHA256withRSA over the exact request body bytes, by the target identity key>
```

Body:

```json
{
  "targetFingerprint": "12:34:…",
  "targetRootUrl": "https://prod-ci.example/",
  "targetFolder": "payments",
  "path": "payments",
  "items": ["payments/settlement-batch"],
  "ts": "2026-12-13T10:00:00Z",
  "nonce": "<b64url 16B>"
}
```

`path` is used by `browse` (the folder to list). `items` is used by `pull` (source full names, 1–1,000).

### Verification on the source (all must pass; otherwise `403 {"error":"not authorised"}`)

1. `targetFingerprint` names a non-revoked `TrustedController`.
2. The signature verifies with that controller's stored public key.
3. `|now − ts| ≤ 300 s` and `ts ≥ controller start time`.
4. The `nonce` has not been seen in the last 10 minutes (it is recorded once verified).
5. `targetFolder`, once normalised, equals or descends from one of `targetScopes`.
6. `path` / every item, once normalised and resolved as SYSTEM, exists and equals or descends from one of `sourceScopes`. A nonexistent item is treated as out of scope for `browse`. For `pull`, the response reports it as `missing` only if it is inside the scope.

The body is capped at 256 KB. Signature-check timing does not depend on which check failed.

### browse response

`200 {"items":[{"path":"payments/settlement-batch","name":"settlement-batch","type":"JOB"},…]}`, listing the direct children of `path`.

### pull response

`200 Content-Type: application/vnd.jenkins.bundle+zip`. The bundle has `secretsMode: IDENTITY`, `recipientFingerprint = targetFingerprint`, `exportedBy: "SYSTEM:<targetFingerprint>"`, and `manifest.sig` signed by the source. Items that are in scope but missing are listed in the response header `X-Jenkins-Promotion-Missing` (comma-separated, URL-encoded). The source appends a `ServedPullRecord`.

### Target-side checks on the response

- `X-Instance-Identity` and `manifest.sig` must verify against the pinned `SourceLink` key. Otherwise the link is marked `IDENTITY_CHANGED` and the target reports "source identity changed".
- `recipientFingerprint` must equal the target's own fingerprint.
- `403` maps to "this controller has not been authorised to pull into this folder".
- The connection uses `ProxyConfiguration`, a 30 s timeout for browse, and 10 min for pull with streaming to the staging file.
