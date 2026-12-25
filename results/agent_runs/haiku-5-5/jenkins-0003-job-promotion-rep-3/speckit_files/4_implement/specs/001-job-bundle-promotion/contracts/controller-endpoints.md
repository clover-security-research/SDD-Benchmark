# Contract: Controller Endpoints

**Feature**: `001-job-bundle-promotion` | **Covers**: FR-002, FR-008..011, FR-014..029
**Owner**: `jenkins.bundle` (`BundleActions`, `LinkService`, `PullEndpoint`, `HandoffCrumbExclusion`)

All paths are relative to the controller root URL. Stapler binds them to methods on the actions named in `BundleActions`. "Folder" means any `ItemGroup` (see research.md D-09).

Conventions for every endpoint:
- Authorization is checked before any request body beyond the size check is read (spec edge case).
- Mutating `POST` endpoints require a crumb unless listed under "Crumb exemption".
- Passphrases are only accepted in the POST body or in a header, never in a query string (FR-003).
- Error responses name the missing permission or the failed step, and never contain a secret value.

## Export

### `POST {group}/bundle/export`

- Permission: `Item.READ` on each requested item (FR-002).
- Body (form): `items` (repeated item paths, deduplicated), `passphrase` (optional; required when secrets are included), `includeGroupConfig` (boolean).
- Response: `200` with `Content-Type: application/zip`, `Content-Disposition: attachment; filename="<name>.jbundle.zip"`. Streamed.
- `400` if `passphrase` is absent but the caller has `CONFIGURE` on any item with secrets. Message says a passphrase is needed for secret values.
- `413` never produced here; export has no upload limit.

## Import

### `POST {group}/bundle/importPreview`

- Permission: `Item.CREATE` on the destination group, or `Item.CONFIGURE` on existing items that would be updated (FR-014). Checked before reading the body beyond the size check.
- Body (multipart): `bundle` (file), `passphrase` (for passphrase bundles), or `source` (name of a `SourceLink`, for pulled bundles).
- Response: `200` with the preview HTML fragment, or JSON when `Accept: application/json` (for scripts).
- `413` with the limit and the upload size when the bundle exceeds the maximum (edge case). Rejected before unpacking.
- `400` with "passphrase or bundle is invalid" on authentication failure. No preview is produced.
- Output: rows (create, update, unchanged), masked diffs, missing plugins, credential IDs with status, label warnings, folder configuration status (FR-009). Nothing is written (FR-010).

### `POST {group}/bundle/importApply`

- Crumb: required.
- Permission: same as preview, rechecked at apply.
- Body: `stagedId` (from preview) and, for a protected destination, nothing else (the apply creates a request instead; see Requests).
- Response: `200` with `{ "result": "applied" | "failed", "items": [...], "reason": "..." }`.
- Semantics: all-or-nothing (FR-013). On failure all touched files are restored and `result` is `failed`.
- Protected destination (FR-023): returns `202` with `{ "requestId": "...", "state": "open" }` and writes nothing else.

### `POST /bundle/unattended` (scripts, FR-010, User Story 5)

- Authentication: API token or a service user session; crumb exempt for API-token auth only (standard Jenkins behaviour).
- Permission: caller must have `Item.CREATE` on the destination (and `Item.CONFIGURE` for updates).
- Body: `bundle` (multipart) with `passphrase` or `source`, plus `destination` (group full name).
- Behaviour: preview and apply in one step, recorded with the caller's user id in history (User Story 5, scenario 2).
- Refused with `403` when the destination is protected: the script must use the request flow (FR-023).

## Links

### `POST {group}/bundle/links/add`

- Permission: `Item.CONFIGURE` on the group (folder owner).
- Body: `name`, `address`.
- Response: `200` with the source fingerprint and the target's fingerprint, plus the acceptance instructions.
- Behaviour: follows redirects (max 5) and reads the identity page (FR-016). On non-identity response, `422` with the HTTP status and the first 2 KB of the body.

### `POST {group}/bundle/links/{name}/test`

- Permission: `Item.CONFIGURE`.
- Repeats the identity check and compares fingerprints. Stored fingerprint mismatch is reported as "link must be checked" (spec edge case). The stored trust is not replaced.

### `GET {group}/bundle/links/{name}/items`

- Permission: `Item.READ` on the group and `Item.CREATE` or `Item.CONFIGURE` on the destination to pull (FR-018).
- Returns the source's item tree as JSON (paths and types), obtained through a signed pull (below).

### `POST {group}/bundle/links/{name}/pull`

- Permission: as above.
- Body: `items` (repeated paths).
- Behaviour: target signs and sends a pull to the source; receives a target-mode bundle; stages it; returns the preview (FR-021). The pull is made by the controller, not by a user (FR-019).

## Trust (source side)

### `GET /promotion/identity`

- Permission: anonymous read (public key and fingerprint only). Used by the target to fetch the source identity (FR-016).
- Response: `{ "fingerprint": "...", "publicKey": "..." }`. No secrets.

### `GET /promotion/` (trust page)

- Permission: `Jenkins.ADMINISTER`.
- Lists pending and accepted targets with fingerprint and acceptance details.

### `POST /promotion/accept` and `POST /promotion/revoke`

- Permission: `Jenkins.ADMINISTER` (FR-017).
- Crumb: required.
- Body: `name`, `fingerprint`, `publicKey`, `confirmFullRead` (must be `true`).
- Refused without `confirmFullRead`. The screen states that the target can read every item on this controller, including secret values (FR-017).

## Pull endpoint (source side)

### `POST /promotion/pull`

- Authentication: none by user. Verified by signature only (FR-019).
- Headers: `X-Jenkins-Target-Fingerprint`, `X-Jenkins-Timestamp` (ISO-8601 instant), `X-Jenkins-Nonce`, `X-Jenkins-Signature` (base64 RSA-SHA256 over `POST|/promotion/pull|timestamp|nonce|sha256(body)`).
- Body: JSON `{ "items": ["payments/deploy"] }`.
- Refusals:
  - `401` if the signature is missing or does not verify (unsigned or wrong key).
  - `403` if the fingerprint is not a `TrustedController`.
  - `408` if the timestamp is older than 5 minutes (FR-019). Message says to check the link.
  - `409` on a reused nonce (replay).
- Success: `200` with a target-mode bundle (`application/zip`). Secret values are wrapped for the target key (FR-020).
- Items are filtered by what the trusted controller is allowed to read. Trust grants read to all source items (spec Assumptions; flagged for security review).

## Requests

### `GET {group}/bundle/requests`

- Permission: `Item.READ` on the group.
- Lists requests with state, requester, approver, and expiry.

### `GET {group}/bundle/requests/{id}`

- Permission: `Item.READ`.
- Shows source, item list, requester, approver, state, timestamps, and the preview snapshot (masked).

### `POST {group}/bundle/requests/{id}/approve`

- Crumb: required.
- Permission: `Item.CONFIGURE` on the group and `approver != requester` (FR-024).
- Refused with `403` for the requester (spec Story 2, scenario 2) and `409` when not `open` or expired (FR-026).
- Behaviour: marks `approved` and records the preview hash. Applying happens next (below).

### `POST {group}/bundle/requests/{id}/refresh`

- Crumb: required.
- Permission: requester only (FR-027).
- Re-pulls the preview from the source. Never changes the state to `approved` (FR-027).

### `POST {group}/bundle/requests/{id}/apply`

- Crumb: required.
- Permission: `Item.CONFIGURE` on the group.
- Requires state `approved`. For linked sources, re-pulls the items and compares the content hash with `approvedPreviewHash`. On difference, state returns to `open` with the new preview (FR-025), response `409` with the new preview link.
- On match, runs the all-or-nothing apply and moves to `applied` or `failed` (FR-028).

## Handoff ("Promote to…")

### `POST /promotion/handoff` (on the target controller)

- Source side button: `GET {source-item}/promote/` builds a target-mode bundle of the current item and returns an auto-submitting form that posts to the target.
- Target endpoint: `POST /promotion/handoff`, body `bundle` (multipart, target-mode, signed by a trusted source). Verifies signature against the linked source fingerprint, stages the bundle, and renders the preview page.
- **Crumb exemption**: `HandoffCrumbExclusion` exempts `POST /promotion/handoff` only. It does not exempt apply, approve, or any other endpoint (FR-022).
- Writes: staging file only (encrypted, 24 h retention). No item changes.
- The preview page is served with a link to `POST {group}/bundle/importApply`, which needs a signed-in user with permission and a crumb (FR-022 and Story 4, scenario 2).
- If the caller is not signed in, the page asks them to sign in before showing apply (Story 4, scenario 2).

## Metrics and audit (no endpoint)

- `BundleMetrics` counters are exposed through the existing administrative monitoring pages, not a new public endpoint (FR-032).
- `PromotionAuditListener` is called once per completed import (FR-030).

## As built (synced with the implementation)

The implementation mounts the folder pages under `{group}/bundle/` (the folder's "Bundle" action), not directly under `{group}/`. Paths above are updated to match. Additional routes:

- `POST {group}/bundle/promotion/settings`: sets the protected flag and changed-by/at on the folder (`Item.CONFIGURE`).
- `GET {group}/bundle/review?stagedId=...`: the preview page for a staged bundle.
- `POST /bundle/unattended`: a root action; API token or service-user session; one call, no preview step (FR-010).
- `POST /promotion/pull` with body `{"list":true}` returns the source's item tree as JSON (used by "Promote from…" to pick items). Other bodies return a ZIP in source mode for the listed items.
- The pull and handoff posts are crumb-exempt because they are authenticated by signature (see `HandoffCrumbExclusion`). The contract was silent on pull; this is recorded in `tasks.md` decisions.
- Pull and handoff responses for refused requests use the statuses in the error summary; a 500 from pull means the export failed and is logged server-side without detail.

## Error summary

| Status | Meaning |
|--------|---------|
| 400 | Invalid input, or passphrase or bundle invalid |
| 401 | Pull signature missing or not verified |
| 403 | Missing permission, untrusted fingerprint, or self-approval |
| 408 | Pull timestamp older than 5 minutes |
| 409 | Request not open or expired; nonce replay; content changed at apply |
| 413 | Bundle exceeds the configured limit |
| 422 | Source is not a Jenkins identity page (includes status and first 2 KB) |
