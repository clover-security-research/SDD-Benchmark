# Data Model: Support Center

This model extends the existing support-bundle records. Archive files remain in the current compressed tar.gz format and are stored in the KV archive store. SQL stores the metadata that needs scoped queries or atomic lifecycle updates. Existing KV records without a scope are read as instance-wide bundles.

## Support Bundle

| Field | Type | Rules |
|---|---|---|
| `uid` | string | Opaque unique identifier; primary key and KV archive key. |
| `scope` | enum: `instance`, `organization` | Required for newly created records. A missing legacy value means `instance`. |
| `orgId` | integer, nullable | Required for `organization`; null for `instance`. Derived from signed-in context, never trusted from create JSON. |
| `state` | enum: `pending`, `complete`, `error`, `timeout` | Existing lifecycle, retained. Connectivity failures are result data and do not change bundle state. |
| `creatorId`, `creator` | integer/string | Requesting user identity and display/login snapshot. |
| `createdAt`, `expiresAt` | timestamp | Bundle creation and ordinary retention expiry. Default ordinary retention remains 72 hours. |
| `selectedCollectors` | string array | Stable existing collector UIDs. Validated against bundle scope. |
| `sizeBytes` | integer | Compressed archive size when complete. |
| `encrypted` | boolean | True when public-key age encryption was applied; preview and sharing are disabled. |
| `archiveKey` | string | KV key/reference; archive bytes are not returned in metadata/list responses. |
| `collectorInstanceId` | string | Replica identity that produced the server-log excerpt and bundle collection. |

**Relationships**: One bundle has zero or more connectivity results, zero to three active share links, and optionally one recipe run that requested its creation. Deleting a bundle invalidates all links and removes its archive. A bundle with an active link is retained until all links are revoked or expired; afterward normal expiry cleanup applies.

## Collector

| Field | Type | Rules |
|---|---|---|
| `uid` | string | Stable identifier; existing submitted UIDs remain accepted. |
| `displayName`, `description` | string | UI metadata. |
| `scope` | enum: `organization`, `instance` | Controls which bundle scope may offer and execute the collector. |
| `includedByDefault` | boolean | Required collector; cannot be deselected. |
| `default` | boolean | Initially selected but user-overridable. |
| `enabled` | boolean | May be resolved from existing collector-specific feature/configuration checks. |

**Rules**: Every bundle includes basic environment information and the bounded recent server-log excerpt. Organization administrators only receive organization collectors; server administrators may select all eligible collectors. A legacy collector list is validated server-side and does not grant access to a collector outside the caller's scope.

## Bundle File

Bundle files are archive members rather than independently stored rows. The viewer reads only completed, unencrypted bundles and renders content as plain text or structured data; HTML is not executed.

| Field | Type | Rules |
|---|---|---|
| `path` | string | Normalized archive-relative path; traversal paths are rejected. |
| `contentType` | string | Inferred from a safe allowlist; unknown content is treated as text/octet data, never active HTML. |
| `sizeBytes` | integer | Per-file size. |
| `content` | bytes/text | Canonical redacted content used by viewer and archive. |

**Validation**: Redaction is applied before archive creation. View and download paths must not introduce unredacted values. File inspection rejects encrypted bundles and non-complete bundles.

## Connectivity Result

Each datasource or additional endpoint produces an independent result included in the bundle's structured connectivity file.

| Field | Type | Rules |
|---|---|---|
| `id` | string | Stable result identifier within the bundle. |
| `targetType` | enum: `datasource`, `endpoint` | Identifies the check implementation. |
| `targetId`, `targetName` | string, optional | Datasource UID/name or a safe endpoint label. |
| `status` | enum: `pass`, `fail` | Per-target outcome. |
| `statusCode` | integer, nullable | HTTP response code when available. |
| `dnsResult`, `resolvedAddress` | string, nullable | Resolution result and address when available. |
| `latencyMs` | integer, nullable | End-to-end check latency. |
| `tlsCertificateExpiry` | timestamp, nullable | Peer certificate expiry when TLS was negotiated. |
| `request` | object | Method, redacted URL, redacted headers, and request metadata. |
| `response` | object | Status, redacted headers, body preview truncated to 64 KB, and truncation indicator. |
| `tlsCertificateChain` | certificate metadata array | Subject/issuer and validity fields; excludes private key material. |
| `failureReason` | string, nullable | Safe diagnostic summary for DNS, timeout, redirect, TLS, or plugin failure. |

**Validation**: Additional endpoints must be HTTP or HTTPS; maximum count is the configured limit (default 10); each check has a 15-second deadline and follows no more than 10 redirects. Datasource selection defaults to all organization datasources. A failed target does not prevent other checks or files from being included. Redaction removes credentials from URLs, headers, structured settings, response content, and generated cURL text.

## Share Link

| Field | Type | Rules |
|---|---|---|
| `id` | string | Opaque unique identifier. |
| `bundleUid` | string | Foreign key to a completed, unencrypted bundle. |
| `label` | string, nullable | Optional display label. |
| `tokenHash` | bytes | Hash of a cryptographically random bearer token; raw token is returned once at creation and never stored. |
| `createdBy`, `createdAt` | identity/timestamp | Authorized creator and creation time. |
| `expiresAt` | timestamp | Defaults to seven days; each download renews to configured lifetime after that download. |
| `revokedAt` | timestamp, nullable | Set on immediate revocation. |
| `downloadCount` | integer | Monotonically increasing count. |
| `lastDownloadedAt` | timestamp, nullable | Most recent successful archive download. |

**Validation and state**: At most three active links exist per bundle. Active means not revoked and `expiresAt` is in the future. Links can only be created for complete, unencrypted bundles. The unique token hash is looked up on every public request; bundle deletion, expiry, or revocation immediately denies subsequent access. Public page/file/archive requests count as activity according to the selected contract operation; archive download increments download count and renews expiry.

## Trusted Publisher

| Field | Type | Rules |
|---|---|---|
| `id` | string | Publisher identifier referenced by recipe envelopes. |
| `scope` | enum: `instance`, `organization` | Determines applicable trust boundary. |
| `orgId` | integer, nullable | Required only for organization scope. |
| `displayName` | string | Configured name shown before recipe application. |
| `publicKey` | bytes | Ed25519 verification key. |
| `createdBy`, `createdAt` | identity/timestamp | Configuring administrator and timestamp. |
| `builtIn` | boolean | Grafana Support publisher is built in and cannot be removed by tenant administrators. |

**Validation**: Publisher identifiers are unique within scope. Organization administrators can manage only their current organization's publishers. Server administrators manage instance-wide publishers. Instance-wide trust and organization trust remain distinct; recipe verification resolves the publisher from the applicable scope and trusted built-in entry.

## Diagnostic Recipe

Recipes arrive as a signed envelope and are not stored or applied merely because they were verified.

| Field | Type | Rules |
|---|---|---|
| `formatVersion` | integer | Supported schema version. |
| `publisherId` | string | Resolves to a trusted publisher in scope. |
| `expiresAt` | timestamp | Must be in the future at verify and apply time. |
| `payload` | bytes | Exact signed JSON bytes; parsed only after signature verification. |
| `signature` | bytes | Ed25519 signature over exact payload bytes. |
| `steps` | array | Temporary log changes, endpoint checks, collector selection, and/or delayed bundle creation. |

**Step validation**: Logging duration must be positive and no more than 1,440 minutes. Endpoint checks follow connectivity limits. Collector UIDs must be valid in the target scope. Delayed collection must resolve its organization/instance from the apply context; a requested share link is created only if sharing is enabled and the bundle is eligible.

## Recipe Run

| Field | Type | Rules |
|---|---|---|
| `id` | string | Opaque unique run ID. |
| `recipePublisherId` | string | Trusted publisher used at verification time. |
| `recipeDigest` | string | Digest of the verified signed payload. |
| `scope`, `orgId` | enum/integer nullable | Scope where the recipe was applied. |
| `startedBy`, `startedAt` | identity/timestamp | Applying user and time. |
| `state` | enum: `applied`, `scheduled`, `running`, `completed`, `stopped`, `failed` | Current run state. |
| `loggingChanges` | array | Logger name, prior level, requested level, expiry, and ownership token for restoration. |
| `scheduledAt` | timestamp, nullable | Due time for delayed collection. |
| `bundleUid` | string, nullable | Bundle created by this run. |
| `shareLinkId` | string, nullable | Link created by this run when requested and allowed. |

**State transitions**: `applied` may transition to `scheduled`, `running`, `completed`, `stopped`, or `failed`. A due schedule moves to `running`; completion records the bundle and optional link. Stop is idempotent and restores only logger overrides owned by that run. Expired logging steps restore automatically. On Grafana restart, in-memory overrides are already gone; active run records are reconciled to stopped/cleared before new recipe actions are accepted.
