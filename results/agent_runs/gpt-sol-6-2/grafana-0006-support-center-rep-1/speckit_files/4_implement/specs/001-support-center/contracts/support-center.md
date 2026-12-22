# Support Center interface contract

## Navigation and compatibility

Under Administration → Support, use `/admin/support` for the active organization. Under Server admin → Support, use `/admin/server/support` for operators with instance access. Each surface exposes bundle list, New bundle, bundle detail and Recipes. Render help and actions using server-supplied capabilities and reauthorize on every request.

Keep `/support-bundles` and `/support-bundles/create` and the existing `/api/support-bundles` list, create, collectors, download and delete routes. Creation keeps the `{ "collectors": [...] }` contract and legacy instance default, and returns 201. The existing download URL redirects for unavailable bundles and serves tar.gz or tar.gz.age as applicable. The existing config keys retain their defaults and meanings.

## Authenticated resources

Use `/api/support-center/org` and `/api/support-center/instance` as scoped prefixes. An instance list can include org bundles for authorized operators, with original scope visible. Instance creation always creates a bundle with instance scope. Org requests derive the current organization from the session. Resources under those prefixes include:

| Method and path | Contract |
|---|---|
| GET `/collectors` | IDs, eligibility, default selection and mandatory selection. |
| GET, POST `/bundles` | Newest-first metadata and share status. POST accepts optional collector IDs, optional datasource keys and approved extra endpoints. Omitted collector and datasource selections use defaults. Explicit empty selections mean none beyond mandatory collectors. Returns 201 with pending metadata. |
| GET, DELETE `/bundles/:uid` | Bundle detail or removal. Detail includes state, creator, scope, size, expiry, encryption and permitted share metadata. Delete returns 204. |
| GET `/bundles/:uid/files`, `/bundles/:uid/files/:fileId`, `/bundles/:uid/download` | Manifest, inert sanitized text and archive attachment. Encrypted bundles expose only authenticated archive download. |
| POST `/bundles/:uid/shares` | Optional label. Returns 201 with metadata and one-time URL. Returns 409 at the three-link limit or for an ineligible bundle. |
| DELETE `/bundles/:uid/shares/:shareId` | Revokes a link and returns 204. |
| GET, POST `/publishers`, DELETE `/publishers/:id` | List effective trust, add a named org public key and remove a managed org key. Instance publishers come from server-admin-managed configuration. |
| POST `/recipes/preview`, POST `/recipes/runs` | Both accept the signed document. Preview returns verified publisher and plain-language steps. Apply returns 201 with run metadata after verifying every step again. |
| GET `/recipes/runs`, GET `/recipes/runs/:uid`, POST `/recipes/runs/:uid/stop` | List and read runs or stop an active run. Status exposes step countdowns, bundle UID and share result or legible failure. |
| POST `/recipes/runs/:uid/share-result` | Authorized one-time claim of the requested URL after successful collection. Later reads show link metadata. |

Use Grafana error responses with safe actionable validation messages. Return 400 for invalid inputs, 403 for missing scope-wide action permissions and 404 for missing or inaccessible records. Poll scoped pending bundle and recipe state. Text rendering escapes JSON, logs, HAR content and response text. HAR shows request list and details, with shell-quoted cURL using only approved fields and explicit credential placeholders.

## Anonymous access

The one-time URL targets `/support/shared#<base64url-token>`. Read the fragment into page memory and clear it from the address bar. Serve a minimal signed-out shell that works with Grafana anonymous authentication disabled. Send the bearer as `Authorization: Bearer <token>` to dedicated same-origin `GET /api/support-center/shared` manifest, `/files/:fileId` and `/download` endpoints under that prefix. Serve the download via authenticated fetch. Use no-store and no-referrer, and redact the header from request logs, tracing and telemetry. Every resource lookup independently validates the verifier, expiry, revocation, bundle state and current sharing availability. Inaccessible links and resources receive a uniform 404.

## Signed recipe format

Envelope fields are `recipe` and `signature`. Recipe version 1 contains `version`, `publisherId`, `expiresAt` (RFC 3339 UTC) and ordered `steps`. Sign the UTF-8 RFC 8785 canonical representation of the recipe object with Ed25519. Signature uses unpadded base64url. Publisher IDs are the lowercase first 16 hexadecimal characters of SHA-256 over the raw 32-byte Ed25519 public key. Reject duplicate keys, unsupported versions, unknown fields or step types, invalid signatures and ambiguous publisher IDs.

Step variants use `type`. `logging` includes `logger`, `level` and integer `durationMinutes`. `endpoint` includes `url` and contributes an authorized probe to the bundle. `collector` includes `collectorId` and contributes an eligible collector. `bundle` includes integer `delayMinutes`, optional `collectors` and optional `share` with optional label. Version 1 permits one bundle step per run and requires one when endpoints or collector steps are present. All contribute to the same applying scope. The bundle step adds mandatory collectors and deduplicates IDs. See [data model](../data-model.md) for lifecycle and scope.
