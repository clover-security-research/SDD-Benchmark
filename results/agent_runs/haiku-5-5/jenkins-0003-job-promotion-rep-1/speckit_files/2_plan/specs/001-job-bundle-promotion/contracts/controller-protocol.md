# Contract: Controller-to-Controller Protocol

Covers FR-020 to FR-028 and FR-041. Decisions: [research.md](../research.md) R8. Requests always go from the **target** to the **source**; the source never calls the target. The user's account on the source is never used (FR-026).

## Identity

- Identity endpoint: `GET {root}/identity` on each controller. Served by `IdentityRootAction`. Response (JSON):

```json
{
  "protocol": "jenkins-bundle/1",
  "fingerprint": "SHA256:3f:a1:...",
  "publicKey": "-----BEGIN PUBLIC KEY-----\n...\n-----END PUBLIC KEY-----\n"
}
```

- `fingerprint` = `"SHA256:"` + colon-separated uppercase hex of SHA-256 over the DER-encoded public key (the same form as `ssh-keygen -l -E sha256` displays, so operators can compare).
- The identity endpoint is public (no credentials), because the link form needs it before any trust exists. It exposes only the public key.

## Link establishment

1. Target folder owner adds a link (`name`, `address`). The target fetches `{address}/identity` following redirects (up to 5). The response must be valid JSON with the fields above and `protocol` = `jenkins-bundle/1`. Otherwise the form shows the final HTTP status and the first 2 KB of the response body (FR-021).
2. The link is stored `pending`. The target displays **its own** fingerprint (FR-022) so the source administrator can compare it.
3. The source administrator (full administrator, FR-031) accepts the target on the source at `POST {source}/bundle/trust` with the target's `fingerprint` and `publicKey`. This creates a `TrustedController` record.
4. The target's connection test (`POST /{folder}/bundle/links/{name}/test`) succeeds once the source trusts it. The link becomes `accepted`.

Only step 3 needs the source administrator (SC-008).

## Signed request

Every request from the target carries these headers:

| Header | Value |
|---|---|
| `X-Jenkins-Bundle-Fingerprint` | target's fingerprint |
| `X-Jenkins-Bundle-Timestamp` | Unix time in milliseconds (UTC) |
| `X-Jenkins-Bundle-Signature` | base64 RSA-SHA256 signature (PKCS#1 v1.5) over the canonical request |

Canonical request, as UTF-8 text with `\n` separators:

```text
<METHOD>\n
<path>\n
<sorted query string, or empty>\n
<timestamp>\n
<lowercase hex SHA-256 of the body, or of the empty body>
```

## Source-side checks (in order; any failure refuses the request)

1. The fingerprint matches a `TrustedController` whose state is accepted. Otherwise `403 source-untrusted` (User Story 3, scenario 4).
2. The timestamp is within 5 minutes of the source's clock, in either direction. Otherwise `403` with `stale-timestamp` (FR-025, User Story 3, scenario 5).
3. The signature verifies with the trusted public key. Otherwise `403` with `bad-signature`.
4. The caller's permissions are not evaluated: the protocol authenticates the **controller**, not the folder owner. Items returned are those matched by the target's **allow-list**, which the source administrator sets when accepting the target (see `TrustedController.allowedPrefixes` in [data-model.md](../data-model.md)). An empty allow-list means nothing can be browsed or pulled. Requests for items outside the list return `403 not-allowed`. This is the decision recorded as risk 1 in [plan.md](../plan.md).

The source logs each accepted and refused request with the target's fingerprint.

## Endpoints on the source (called by the target)

### `GET {source}/bundle/protocol/tree`

Returns the item tree (paths and types) that the target may browse. Used by the tree view (FR-024).

### `POST {source}/bundle/protocol/export`

Body: `{"items": ["payments/settlement-batch"]}`. Returns a `pull` bundle ([bundle-format.md](bundle-format.md), `encryption.mode = "pull"`):

- The configurations are the same as a manual export of those items (User Story 3, scenario 3).
- The content key is random AES-256 (32 bytes), used with AES-256-GCM for the secrets section.
- The content key is wrapped with the **target's** public key using RSA-OAEP with SHA-256 and MGF1-SHA-256, and stored in `encryption.wrappedKey`. Only the target can unwrap it (FR-027).
- Items the source no longer has return `404 not-found` with the missing path. The target does not partially apply (FR-041 applies to apply, and a missing item is also a failure before preview).

### `POST {source}/bundle/trust` (administrator, browser or CLI; not a signed request)

Accepts a target identity for the administrator to accept. Form: `name`, `fingerprint`, `publicKey`, `allowedPrefixes` (item paths or folder prefixes the target may browse and pull; may be empty, which allows nothing). This is the one administrator action required to establish a link (FR-023, SC-008). The administrator must hold full administrator rights (FR-031).

Subsequent promotions to this link need no source-side action (SC-008). To change what the target may pull, the administrator edits the allow-list; the spec does not define revocation beyond this (spec Assumptions).

## Apply-time fetch for approved requests (FR-037)

When an approved request comes from a linked source, apply runs the export again with the same item list, then runs the normal apply on the fresh bundle. The approval remains valid only while the item list is unchanged (FR-038).

Failures at this step (source unreachable, untrusted, item deleted) abort the apply with no partial change (FR-041) and the request moves to `failed` with the reason.

## Failure semantics

| Condition | Target behaviour |
|---|---|
| Source unreachable | Preview or apply refused with `502 source-unreachable`; no change. |
| Source no longer trusts target | `403 source-untrusted`; link state moves to `pending`. |
| Signature or timestamp invalid | Source refuses; target shows the source's error code. |
| Item deleted on source before apply | Apply refused, named item reported, no change (FR-041, Edge Cases). |
| Source returns a bundle with an invalid wrapped key | Import refused as a bad bundle. |

## Secret handling in pulls

- The source decrypts its own configuration secrets (master key) and re-protects them only for the target's key. No passphrase is involved (FR-027).
- Plaintext secrets are never written to disk on the target; they are re-encrypted with the target's master key (`Secret.fromString`) during apply (research.md R4).
- Transport security: the protocol runs over the controllers' HTTPS root URLs. Plain HTTP is allowed only when the administrator chooses it; the link form warns.
