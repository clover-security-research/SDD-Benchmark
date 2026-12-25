# Contract: Controller-to-Controller Protocol

Covers FR-020 to FR-028 and FR-041. Decisions: [research.md](../research.md) R8. Requests always go from the **target** to the **source**, with one exception: the handoff push of "Promote to…" (see *Handoff staging*), which the source sends to the target. The user's account on the source is never used (FR-026).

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

## Handoff staging (target endpoint, User Story 4)

`POST {target}/bundle/protocol/handoff`, on a folder or on the root. It is the endpoint that the source's "Promote to…" action calls (T060, T061).

- Signed with the same headers as every protocol request. The caller must be an **accepted** `SourceLink` of that folder (the target's own record of the source, checked by fingerprint and signature). An unknown or pending source gets `403 source-untrusted`.
- Body: a `pull` bundle as `application/zip`, at most `maxBundleBytes`. A passphrase bundle is refused as `bad-bundle`.
- The bundle is unlocked with the target's own key and staged as a preview (`PreviewStore`), with `sourceKind = handoff`. Nothing on the target changes (FR-010).
- Response: `201 Created` with `{"token": "..."}`. The token is single-use and expires 10 minutes after it is issued (`HandoffTokens`).
- The source then sends the user's browser to `{target}/bundle/handoff?token=...` (`302 Found`). The target's handoff page renders the preview for the browser user and never applies.

### Handoff sequence

1. The user on the source opens `{item}/bundle/promoteTo` and gives the target controller's root URL and the folder on the target (an empty folder means the root).
2. The source fetches `{target}/identity` (public GET, redirects followed) to get the target's public key. This is the one request the source sends that is not a handoff push, and it carries no credentials.
3. The source exports the item for that key (`Protection.recipient`) to a temporary file, under the user's own identity, which is the user's `Item.EXTENDED_READ`.
4. The source pushes the file to step *Handoff staging* with its signature, and gets the token.
5. The browser is redirected to the target's handoff page. The user must be signed in on the target. Only the crumbed apply `POST` of the preview changes anything.

## Decisions taken where the contract was loose

| # | Decision | Why |
|---|---|---|
| D1 | The source calls the target only for the handoff push and the public identity GET. All other requests still go from the target to the source. | Staging a handoff needs the bundle to reach the target, and the browser is not a reliable carrier for a large encrypted bundle. |
| D2 | The handoff push is authorised by the target's accepted `SourceLink` in the target folder, not by a `TrustedController` on the source. | The target is where the apply happens, so the target decides which sources may stage into a folder. The source's administrator does not need to act for a handoff. |
| D3 | `promote-to` takes a target **URL** and a **folder** on the target, not a link name. | Links are target-side records (per folder). The source has no address for a target that is only a name, and `TrustedController` records do not store one. |
| D4 | A pull or a handoff carries exactly one item. The body is still `{"items": [...]}`, and more than one item gives `400 bad-request`. | The exporter writes one item tree per bundle. Combining several trees is a format change, so it is deferred. |
| D5 | Protocol exports run as `ACL.SYSTEM2`, limited by the caller's allow-list. The caller's fingerprint is recorded as the exporter (`controller <fingerprint>`). | The calling controller is not a Jenkins user (FR-026). The allow-list is the only authority for what may leave the source. |
| D6 | Handoff previews are staged as `SYSTEM2`, so their rows are actionable. The handoff page recomputes the permission of each row for the browser user, strips diffs the user may not read, and offers no apply action when nothing is allowed. | The source's signed request is not a browser user. The applier still checks each row when the apply `POST` runs. |
| D7 | The handoff token is claimed by the first browser session that presents it. A claim consumes the token, so it cannot be redeemed twice. A request with no session does not consume it. | The source cannot know the browser session on the target, so binding happens at the first presentation. Tokens are in memory, so a restart invalidates pending handoffs. |
| D8 | A non-identity address answers `422` with `{"error": "not-identity", "message", "status", "body"}`. `status` is the HTTP status of the last response and `body` is its first 2 KB (FR-021). | This is the contract's form, with its fields named. |
| D9 | Trust acceptance requires the fingerprint to equal the fingerprint of the submitted key. `allowedPrefixes` is one item or folder per line, or comma separated. Slashes at the ends are removed, and an empty list allows nothing. | The administrator can paste a fingerprint and a key that belong to different controllers. This check catches it. |
| D10 | Signed requests never follow redirects. A 3xx on a signed request is an error, and the message says to update the link address. | The signature covers the path, so a redirect to another path would be signed for the wrong request. |
| D11 | The timestamp window is inclusive: a request exactly 5 minutes away is accepted. The check runs before the signature. | The contract says "within 5 minutes". |
| D12 | Link state: a connection test moves a link to `accepted`. If the source later reports the target untrusted, the link returns to `pending`. A changed source fingerprint is refused, and the link must be added again. | Matches data-model.md State transitions. |

## Errors added by this implementation

| Code | HTTP | Where |
|---|---|---|
| `not-identity` | 422 | `POST {folder}/bundle/links`, `POST .../test`, `POST {item}/bundle/promoteTo` (FR-021) |
| `bad-request` | 400 | `items` with zero or several entries, unparseable JSON, malformed address, a name that is not valid |

