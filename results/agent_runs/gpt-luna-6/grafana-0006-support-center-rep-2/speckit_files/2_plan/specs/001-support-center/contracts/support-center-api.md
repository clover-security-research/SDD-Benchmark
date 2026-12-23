# Support Center API Contract

This contract extends the existing Grafana HTTP API. Organization scope comes from the authenticated user's current organization and is checked on every operation. The optional `scope` selector does not grant permission. The established create body with only `collectors` remains valid and continues to create an instance-wide bundle; the UI sends `scope: "organization"` for an organization bundle.

## Authenticated bundle API

Existing routes and their response conventions remain in place.

| Method and path | Request | Response | Access |
|---|---|---|---|
| `GET /api/support-bundles?scope={instance\|organization}` | Optional scope filter. | `200` list of scoped summaries, newest first. Each summary includes `uid`, `scope`, optional `orgId`, `state`, `creator`, `createdAt`, `expiresAt`, `sizeBytes`, `encrypted`, and share status. | Bundle reader in matching scope. Organization result is always limited to current organization. |
| `POST /api/support-bundles` | `{ "collectors": ["plugins"], "scope": "organization", "connectivity": { "datasourceUIDs": ["..."], "endpoints": [{"url":"https://example.test/health"}] } }`. `scope`, `connectivity`, and `endpoints` are additive optional fields; `collectors` remains compatible. | `201` pending bundle summary. Invalid collector, URL, scope, or endpoint count returns `400`; missing permission returns `403`. | Bundle writer; `scope` must be authorized. |
| `GET /api/support-bundles/collectors?scope={instance\|organization}` | Optional scope. | `200` collectors with UID, display name, description, required/default flags, and scope. | Bundle writer in matching scope. |
| `GET /api/support-bundles/:uid` | None. | Existing tar.gz (or `.tar.gz.age` when encrypted) download. | Bundle reader for the bundle scope. |
| `GET /api/support-bundles/:uid/files` | None. | `200` `{ "files": [{"path":"...","contentType":"text/plain","sizeBytes":123}] }`. | Bundle reader; complete, unencrypted bundle only. |
| `GET /api/support-bundles/:uid/files/*path` | Archive-relative path. | `200` file content rendered as safe plain text/JSON; `404` for absent path. | Bundle reader; complete, unencrypted bundle only. |
| `DELETE /api/support-bundles/:uid` | None. | `200` on deletion; deletion revokes every share link. | Bundle delete permission in matching scope. |

The list and download endpoints keep their existing paths. `scope=organization` is always resolved against the authenticated current organization, and requests for a bundle outside the caller's permitted scope return the same not-found response as an unknown UID.

## Share-link management API

| Method and path | Request | Response | Access |
|---|---|---|---|
| `GET /api/support-bundles/:uid/share-links` | None. | `200` link metadata: label, creation time, expiry, download count, most recent download, revoked state. Raw tokens are never returned. | Share manager for bundle scope. |
| `POST /api/support-bundles/:uid/share-links` | `{ "label": "Case 123" }` (label optional). | `201` link metadata plus one-time `url` containing a cryptographically random token. `409` if three active links exist or bundle is ineligible. | Share manager for bundle scope; completed and unencrypted bundle required. |
| `DELETE /api/support-bundles/:uid/share-links/:linkId` | None. | `204` after immediate revocation. | Share manager for bundle scope. |

Link expiry defaults to seven days, subject to configured lifetime. A successful archive download extends expiry to the configured lifetime after download and increments count atomically. Revoked, expired, deleted, or encrypted bundle shares cannot be read.

## Public share API

These routes intentionally bypass Grafana account authentication. The opaque URL token is the sole bearer credential; each request validates its hash, expiry, revocation state, bundle eligibility, and current bundle retention. Responses use `Cache-Control: no-store` and `Referrer-Policy: no-referrer`; tokens must not appear in application logs.

| Method and path | Request | Response |
|---|---|---|
| `GET /api/support-shares/:token` | Bearer token in path. | `200` safe bundle summary and eligible file list. Invalid, expired, revoked, or deleted link returns `404`. |
| `GET /api/support-shares/:token/files/*path` | Bearer token and archive-relative path. | `200` redacted plain-text/structured content; `404` for invalid link or missing file. |
| `GET /api/support-shares/:token/download` | Bearer token. | Archive download; atomically increments link download count and renews expiry. Invalid link returns `404`. |

The signed-out UI route is `/support/share/:token`; it requests these public API routes and renders content as text, never HTML. Public access is read-only and does not expose bundle management, publisher, or recipe operations.

## Trusted publisher API

| Method and path | Request | Response | Access |
|---|---|---|---|
| `GET /api/support-center/publishers?scope={instance\|organization}` | Optional scope. | `200` publisher identifiers, display names, key fingerprints, and built-in status; never private key material. | Publisher manager in matching scope. |
| `POST /api/support-center/publishers` | `{ "scope":"organization", "id":"publisher-id", "displayName":"Publisher", "publicKey":"<base64 Ed25519 key>" }`. | `201` publisher metadata; duplicate or malformed key returns `400`/`409`. | Publisher manager; organization scope is current organization. |
| `DELETE /api/support-center/publishers/:id?scope=...` | None. | `204` on removal; built-in publisher removal is rejected. | Publisher manager in matching scope. |

## Recipe API

| Method and path | Request | Response | Access |
|---|---|---|---|
| `POST /api/support-center/recipes/verify` | `{ "recipe": {"formatVersion":1,"publisherId":"...","expiresAt":"...","payload":"<base64 bytes>","signature":"<base64 signature>"} }` | `200` verified publisher display name and validated plain-language proposed steps; invalid, expired, or untrusted recipe returns `400` and applies no action. | Recipe apply capability for target scope. |
| `POST /api/support-center/recipes/apply` | Same signed envelope and optional apply confirmation identifier returned by verify. | `202` recipe-run summary with `id`, state, scope, step status, countdowns, and schedule. Refuses invalid or expired recipes and untrusted publishers. | Recipe apply capability for target scope. |
| `GET /api/support-center/recipe-runs/:id` | None. | `200` run state, publisher, actions, logging countdowns, scheduled bundle/link status, and resulting bundle ID. | Reader in matching scope. |
| `POST /api/support-center/recipe-runs/:id/stop` | None. | `200` stopped run after restoring its active logging overrides. | Recipe apply capability in matching scope. |

Verification is side-effect free. Apply rechecks publisher trust and expiry to prevent a verify/apply race. The server validates recipe collectors and endpoints against the same scope and configured limits used for interactive bundle creation.

## Frontend settings contract

Frontend settings add `supportCenterEnabled`, organization-bundle enablement, share-link enablement, maximum endpoint count, log-line limit, and link lifetime. Existing `supportBundlesEnabled` remains available during route migration. The UI uses these settings for navigation and affordances; backend authorization and configuration remain authoritative.
