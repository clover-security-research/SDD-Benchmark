# Contract: Support Center HTTP API

**Feature**: [spec.md](../spec.md) | **Plan**: [plan.md](../plan.md) | **Data model**: [data-model.md](../data-model.md)

This is the contract between the Go API layer and the frontend, and the external contract for scripts. All routes are JSON unless noted. Errors use Grafana's standard `{ "message": "..." }` body.

Compatibility rules:
- `POST /api/support-bundles` keeps accepting `{"collectors": [...]}` (FR-006, SC-009). New fields in the response are additive.
- Existing response fields are not renamed or removed.
- Every route is behind the `supportCenter` toggle. With the toggle off, only the existing instance routes exist, with their existing behaviour.

## Instance routes (existing, extended)

Base: `/api/support-bundles`. Requires `GrafanaAdmin` when `[support_bundles] server_admin_only = true` (default).

| Method | Path | Permission | Behaviour |
|---|---|---|---|
| GET | `/` | `support.bundles:read` | List all bundles (instance and org), newest first. Each item includes `orgId` and `scope` |
| POST | `/` | `support.bundles:create` | Create an instance-scoped bundle. Body: `{"collectors": ["..."]}`. Response includes `orgId: 0`, `scope: "instance"` |
| GET | `/:uid` | `support.bundles:read` | Download archive (`application/tar+gzip`, or `.tar.gz.age` when encrypted) |
| DELETE | `/:uid` | `support.bundles:delete` | Delete bundle and revoke its share links (FR-026) |
| GET | `/collectors` | `support.bundles:create` | List collectors. Returns all scopes |

### Create response (both org and instance)

```json
{
  "uid": "string",
  "state": "pending",
  "creator": "string",
  "createdAt": 0,
  "expiresAt": 0,
  "orgId": 0,
  "scope": "instance",
  "collectors": ["basic", "serverlog"],
  "encrypted": false,
  "shareLinks": []
}
```

## Organization routes

Base: `/api/org/support-bundles`. Scoped to the request's current org. Requires the support roles in that org. Editors and Viewers receive `403` (User Story 1, scenario 4).

| Method | Path | Permission | Behaviour |
|---|---|---|---|
| GET | `/` | `support.bundles:read` | List bundles of the current org only, newest first (FR-007) |
| POST | `/` | `support.bundles:create` | Create an org-scoped bundle. Body: `{"collectors": [...], "dataSourceUids": [...], "endpoints": ["https://..."]}`. `dataSourceUids` empty means all data sources in the org. `endpoints` max `connectivity_max_endpoints` (default 10) |
| GET | `/:uid` | `support.bundles:read` | Download archive. `404` if the bundle is not in the current org |
| GET | `/:uid/files` | `support.bundles:read` | List files and their types for the viewer |
| GET | `/:uid/files/:name` | `support.bundles:read` | File content (text). Refused for encrypted bundles (FR-021) |
| DELETE | `/:uid` | `support.bundles:delete` | Delete and revoke links |
| GET | `/collectors` | `support.bundles:create` | Org-scoped collectors only (FR-004) |
| GET | `/:uid/connectivity` | `support.bundles:read` | Summary table (FR-015) and records |

### Create errors

| Status | When | Message |
|---|---|---|
| 400 | More than `connectivity_max_endpoints` endpoints | "a maximum of 10 additional endpoints is allowed" |
| 400 | Endpoint not `http` or `https` | "endpoint must be an http or https URL" |
| 400 | Collector unknown or wrong scope | "collector <uid> is not available for organization bundles" |
| 403 | `org_bundles_enabled = false` | "organization support bundles are disabled" |

## Share routes

Organization share management (requires `support.bundles:create`, and `share_links_enabled = true`):

| Method | Path | Behaviour |
|---|---|---|
| POST | `/api/org/support-bundles/:uid/shares` | Body: `{"label": "optional"}`. Response: `{ "id", "label", "url", "expires", ... }`. `url` is returned **only** in this response (FR-022). Refused with `409` when 3 active links exist (FR-024, scenario 4) |
| GET | `/api/org/support-bundles/:uid/shares` | List links: label, created, expires, downloadCount, lastDownload, revoked. No token or URL (FR-025) |
| DELETE | `/api/org/support-bundles/:uid/shares/:id` | Revoke immediately (FR-025) |

Anonymous (no session, no cookies required). Token-scoped:

| Method | Path | Behaviour |
|---|---|---|
| GET | `/api/support-bundles/shared/:token` | Bundle metadata and file list. `404` for unknown, revoked, expired or deleted links (FR-023, SC-008). The response never includes other bundles or org data |
| GET | `/api/support-bundles/shared/:token/files/:name` | Text file content. Refused for encrypted bundles (FR-021) |
| GET | `/api/support-bundles/shared/:token/archive` | Archive download. Increments `downloadCount` and sets `lastDownload` (FR-025) |

Frontend page: `GET /support/shared/:token` (restricted route tree; FR-023, research Decision 8).

## Recipe routes

Base: `/api/org/support-recipes` for organization recipes; `/api/support-recipes` for instance recipes (Phase 5, `server_admin_only` applies).

| Method | Path | Permission | Behaviour |
|---|---|---|---|
| POST | `/verify` | `support.bundles:create` | Body: `{"recipe": {...}}` (raw recipe JSON). Verifies only. Response: `{ "verified": true, "publisher": {"keyId", "displayName", "type"}, "title", "expires", "steps": [{"type", "description"}] }`. Nothing is stored or applied (FR-029–FR-031) |
| POST | `/` | `support.bundles:create` | Verify and apply. Response `201` with the run (`id`, `state`, `steps`, `bundleState`, `countdowns`). `409` if the recipe id was already applied in this org (FR-041) |
| GET | `/` | `support.bundles:read` | List runs for the org, newest first |
| GET | `/:id` | `support.bundles:read` | Status card data: active log overrides with `endsAt` and `remainingSeconds`, bundle state, share link id and label |
| POST | `/:id/stop` | `support.bundles:create` | Stop now: restores every level changed by this run immediately; sets `state: stopped` (FR-039). Does not cancel a scheduled bundle (A-06) |

### Verification refusal

Returned as `422` with a machine-readable `code` and a message. Nothing is applied.

| `code` | When | Message |
|---|---|---|
| `signature_invalid` | Signature does not match content (FR-030) | "the recipe signature is not valid" |
| `publisher_untrusted` | Key identifier unknown in the org's trust set (FR-030, US7-2) | "publisher key <keyId> is not trusted; the publisher must be added" |
| `expired` | Past `expiresAt` (FR-030) | "the recipe has expired" |
| `invalid_step` | Unknown step type, `durationMinutes` outside 1–1,440, unknown logger, collector not valid for scope (FR-037) | Names the step |
| `malformed` | Not valid recipe JSON or schema | "the recipe is not valid" |

## Publisher routes

Organization publishers (requires `support.bundles:publish`; FR-032, A-12):

| Method | Path | Behaviour |
|---|---|---|
| GET | `/api/org/support-publishers` | List org publishers: `keyId`, `displayName`, `createdBy`, `created`. Instance and built-in publishers are listed with `type` but cannot be removed here |
| POST | `/api/org/support-publishers` | Body: `{"displayName": "...", "publicKey": "<base64>"}`. Refused if `keyId` does not match the key (FR-033, US7-5) |
| DELETE | `/api/org/support-publishers/:keyId` | Remove. Recipes signed by it can no longer be applied (spec edge case); already applied overrides keep running until they end |

## Settings

Under `[support_bundles]` in `conf/defaults.ini` (documented in the configuration reference):

| Key | Default | Requirement |
|---|---|---|
| `enabled` | `true` | Existing |
| `server_admin_only` | `true` | Existing; FR-046 |
| `public_keys` | `""` | Existing; encryption (FR-021) |
| `org_bundles_enabled` | `true` | FR-043 |
| `share_links_enabled` | `true` | FR-044 |
| `connectivity_max_endpoints` | `10` | FR-047 |
| `server_log_lines` | `2000` | FR-047, FR-017 |
| `share_link_ttl` | `168h` | FR-047, FR-027 |
| `recipe_publisher_keys` | `[]` (JSON array) | FR-032, research Decision 10 |

## Observability contract

- Log lines (FR-048): `supportbundle.service` info lines for `bundle created|downloaded|shared|revoked|deleted` and `recipe applied|stopped|refused`, with `bundleUid`, `orgId`, `login`, and `shareLabel` where applicable.
- Metrics (research Decision 13): `grafana_support_bundle_creation_duration_seconds{scope}` histogram; `grafana_support_bundle_share_downloads_total` counter.
