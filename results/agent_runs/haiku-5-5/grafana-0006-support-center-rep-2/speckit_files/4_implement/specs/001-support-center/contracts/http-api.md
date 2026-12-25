# Contract: Support Center HTTP API

**Feature**: `001-support-center` | **Data model**: [../data-model.md](../data-model.md) | **Research**: [../research.md](../research.md)

All endpoints exist only when the `supportCenter` toggle is on. With the toggle off, the existing `/api/support-bundles` endpoints behave exactly as today (FR-047).

Errors use the existing Grafana error envelope (`{ "message": "..." }`). Share-page errors are always the generic `not available` message (FR-031).

## A. Instance endpoints (existing family, server admin scope)

With the toggle on, every route in this section also requires GrafanaAdmin, in addition to the permission shown. An org admin gets 403 even though the organization roles hold the same action names (tasks.md decision 29).

Existing, unchanged request format (FR-005):

| Method | Path | Permission | Notes |
|---|---|---|---|
| GET | `/api/support-bundles` | `support.bundles:read` | Lists **instance-scoped** bundles only (pre-existing bundles are instance-scoped, FR-048) |
| POST | `/api/support-bundles` | `support.bundles:create` | Body `{ "collectors": [uid...] }`, unchanged. Response additionally includes `scope: "instance"` and `orgId` omitted (FR-005) |
| GET | `/api/support-bundles/:uid` | `support.bundles:read` | Archive download, unchanged |
| DELETE | `/api/support-bundles/:uid` | `support.bundles:delete` | Revokes all share links (FR-028) |
| GET | `/api/support-bundles/collectors` | `support.bundles:create` | Returns every collector (instance page offers all, FR-003) |

New instance-scoped endpoints:

| Method | Path | Permission | Notes |
|---|---|---|---|
| POST | `/api/support-bundles/:uid/share-links` | `support.bundles:share` | Body `{ "label"?: string }`. Returns link metadata and the token **once** |
| GET | `/api/support-bundles/:uid/share-links` | `support.bundles:read` | Lists links with label, created, expiry, download count, last download (FR-026) |
| DELETE | `/api/support-bundles/:uid/share-links/:linkUid` | `support.bundles:share` | Revokes immediately (FR-026) |
| GET | `/api/support-bundles/:uid/files` | `support.bundles:read` | File list with sizes (viewer; refused when encrypted, FR-021) |
| GET | `/api/support-bundles/:uid/files/*path` | `support.bundles:read` | One file for the viewer (refused when encrypted) |
| POST | `/api/support-recipes` | `support.bundles:create` | Body `{ "envelope": {...} }` (verify only, no apply). Returns steps and badge data |
| POST | `/api/support-recipes/apply` | `support.bundles:create` | Body `{ "envelope": {...} }`. Verifies, then applies (FR-042) |
| GET | `/api/support-recipes/applied` | `support.bundles:read` | Lists applied recipes with countdowns (FR-043) |
| POST | `/api/support-recipes/applied/:uid/stop` | `support.bundles:create` | Stop now: all that recipe's logging overrides end immediately (FR-042) |
| GET/POST/DELETE | `/api/support-publishers`, `/api/support-publishers/:uid` | `support.publishers:manage` | Server-admin scope, instance publishers (FR-037) |

## B. Organization endpoints (new family, current organization scope)

Every handler takes the organization from the request context. A bundle whose `orgId` differs returns `404` (no cross-org disclosure).

| Method | Path | Permission | Notes |
|---|---|---|---|
| GET | `/api/org/support-bundles` | `support.bundles:read` | Only this org's bundles, newest first, with state, creator, size, expiry, share status (FR-006) |
| POST | `/api/org/support-bundles` | `support.bundles:create` | Body `{ "collectors": [uid...], "extraEndpoints"?: [url...], "dataSourceUids"?: [uid...] }`. Collectors filtered to org scope (FR-003). `extraEndpoints` and `dataSourceUids` apply only when the `connectivity` collector is selected. `dataSourceUids` is optional: when it is absent every data source in the organization is checked, and an empty list checks none. An unknown UID is reported in the summary as `fail` with reason `not-found`. Refused with a clear message when more than `extra_endpoint_max` (10) endpoints or a non-http(s) URL (US4 scenario 5); nothing is created in that case (400) |
| GET | `/api/org/support-bundles/collectors` | `support.bundles:create` | Organization-scoped collectors only (FR-003) |
| GET | `/api/org/support-bundles/:uid` | `support.bundles:read` | Archive download |
| DELETE | `/api/org/support-bundles/:uid` | `support.bundles:delete` | |
| POST, GET, DELETE | `/api/org/support-bundles/:uid/share-links[/:linkUid]` | `support.bundles:share` (create, revoke), `support.bundles:read` (list) | Same semantics as section A |
| GET | `/api/org/support-bundles/:uid/files[/*path]` | `support.bundles:read` | Viewer (FR-019) |
| POST | `/api/org/support-recipes`, `/api/org/support-recipes/apply`; GET `/api/org/support-recipes/applied`; POST `.../applied/:uid/stop` | as section A | Organization scope; org publishers consulted (FR-038) |
| GET, POST, DELETE | `/api/org/support-publishers[/:uid]` | `support.publishers:manage` | Org admins only in their own org (FR-037). Body and responses: section D |

## C. Public share endpoints (no sign-in)

Served under the unauthenticated API prefix. Token in the path, never in a query string (Referer leakage).

| Method | Path | Behaviour |
|---|---|---|
| GET | `/api/public/support-bundles/share/:token` | JSON file list, or the generic `not available` response (FR-031). Refused for encrypted bundles (FR-021) |
| GET | `/api/public/support-bundles/share/:token/files/*path` | One file for the viewer |
| GET | `/api/public/support-bundles/share/:token/archive` | Archive download. Sets `expires_at = now + TTL` (FR-029); increments `download_count`, sets `last_downloaded_at`; logs one line (FR-032); increments the share-download counter (FR-052) |

Required response headers on every share response: `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, `X-Content-Type-Options: nosniff`.

**Frontend page**: `/support-bundles/share/:token` (no sign-in) renders the file list, viewer and download using the endpoints in this section.

## D. Request and response shapes

Full shapes are defined by the Go structs in `supportbundlesimpl` and the TypeScript types in `public/app/types/supportBundles.ts`. Key fields:

- Bundle: `uid`, `state`, `creator`, `createdAt`, `expiresAt`, `scope`, `orgId` (organization scope only), `collectors`, `size`, `encrypted`, `recipeUid`, `shareLinks` (summary list).
- Share link create response: `uid`, `label`, `token` (returned once), `createdAt`, `expiresAt`, `url` (built from the app URL and `/support-bundles/share/<token>`).
- Share link list item: `uid`, `label`, `createdAt`, `expiresAt`, `revokedAt`, `downloadCount`, `lastDownloadedAt`. Never includes the token or its hash.
- Recipe verify response: `title`, `publisher` (`displayName`, `keyId`, `type`), `badge` (`"Verified · <name>"`), `steps` (plain-language strings, FR-033), `expiresAt`.
- Publisher create body (both families): `{ "displayName": string, "publicKey": string }`. `publicKey` is the Ed25519 public key as exactly 64 hexadecimal characters (32 bytes). The key ID is derived on the server (first 16 hex characters of SHA-256 of the key). A wrong length or non-hex key is 400 with "The public key is not a valid Ed25519 public key: it must be 64 hexadecimal characters (32 bytes)." A key already added in the same scope and org is 409. Create returns 201 with a publisher item.
- Publisher item (list and create): `uid`, `displayName`, `keyId`, `type` (`builtin` | `instance` | `organization`), `active`, `removable`, `createdBy`, `createdAt`. The list holds the built-in publisher (always listed, `active` false while its key is the placeholder), the instance publishers from `[support_bundles] recipe_publishers` (`removable` false), and the scope's stored publishers. The organization list is trusted in that org, so it holds the built-in and configured publishers too.
- Publisher delete: the built-in publisher returns 409 in both families. A configured publisher returns 409 on the instance family. Any other UID that is not in the caller's scope returns 404.

## E. Status codes

| Case | Code |
|---|---|
| Org mismatch, unknown UID, toggle off for org route | 404 |
| No permission | 403 |
| Share link limit reached (3) | 409 with explanation (US2 scenario 2) |
| Invalid URL, too many endpoints, bad recipe (signature, unknown key, expired, duration above 1440) | 400 with a clear message; nothing applied |
| Share page failure of any kind | 404 with the generic `not available` message |
