# Support Center Data Model

## Support bundle

Represents a diagnostic archive and its lifecycle.

- Identity: UID.
- Ownership: scope (`organization` or `instance`), organization ID when organization-scoped, creator identity, and optional originating recipe run.
- Collection: selected collector IDs, creation replica ID, and optional connectivity result references.
- Lifecycle: state (`pending`, `complete`, `error`, or `timeout`), created time, expiry time, archive size, and encryption-enabled indicator.
- Content: archive bytes remain in the existing shared KV-backed bundle record. The list response omits bytes. Existing records without scope or organization metadata are interpreted as instance-wide.
- Relationships: one bundle may have zero to three active share links and may be associated with one recipe run.

Validation and access rules:

- Organization bundles must have an organization ID and may contain only collectors and data sources visible in that organization.
- Instance-wide bundles require server-admin authorization. Organization users cannot request instance scope by submitting a request field.
- Collectors marked always-included are included by the service regardless of client selection. Collector IDs are validated against the current scope.
- New bundles expire after the existing 72-hour retention unless an active share requires longer retention. A bundle with an active share is retained through the final active share expiry.
- State transitions are pending to complete, error, or timeout; terminal states do not transition back to pending. Deletion removes the archive and revokes all associated links.

## Collector

Represents one registered diagnostic source.

- Identity: stable collector UID, display name, and description.
- Scope: `organization` or `instance`.
- Selection: always-included flag and default-selected flag.
- Execution: collector callback receives a request context containing the effective scope and organization ID when applicable.

Validation rules:

- The server filters collector discovery by scope and rejects submitted collectors unavailable to that scope.
- Organization collectors must obtain data through organization-filtered services and must not read instance-wide settings.
- The base environment and server-log excerpt are always included. The log excerpt defaults to the most recent 2,000 lines and records the source replica ID.
- Setting names containing password, secret, token, or key are redacted before archive creation. HTTP authorization and cookie headers are redacted as well.

## Connectivity result and exchange

Represents one data-source or additional-endpoint check and its recorded HTTP activity.

- Target: target type (`dataSource` or `endpoint`), stable target ID where available, display name, and sanitized URL.
- Summary: pass/fail, HTTP status when available, DNS result, resolved address, latency, TLS expiry, and failure category/message.
- Exchange: sequence number, request method and URL, sanitized request headers, response status and headers, elapsed time, TLS certificate chain summary, response content, and truncation indicator.
- Relationships: one bundle contains results for all requested targets; one result may contain multiple exchanges, such as redirects.

Validation rules:

- At most 10 additional endpoint URLs are accepted. Each URL must use HTTP or HTTPS and is checked from the Grafana server with a 15-second timeout and at most 10 redirects.
- Redirects are revalidated and cannot change to a non-HTTP(S) scheme. A failed target is recorded and does not stop the other targets.
- Capture up to the first 64 KB of response content per exchange. Render captured content as text only.
- Data-source targets are resolved from the current organization and selected subset; omitted selection means all organization data sources.
- Each recorded exchange can be transformed into a Copy as cURL command. Credential-bearing headers are not included in the copied command.

## Share link

Represents time-limited anonymous access to one completed bundle.

- Identity: share ID, bundle UID, and protected credential digest.
- Display: optional label and creation time.
- Lifecycle: expiry time, revoked time or active state, download count, and last successful download time.
- Scope: the bundle UID is the only accessible resource; share access cannot list other bundles.

Validation and state rules:

- The raw URL credential is generated from 32 random bytes and returned only when the share is created. Only its SHA-256 digest is stored.
- Maximum three active shares per bundle. A share can be created only for a completed bundle.
- Default expiry is seven days after creation. A successful download extends expiry to seven days after that download; a view does not extend it.
- A share is inaccessible after expiry, revocation, or bundle deletion. Revoking is immediate. Bundle deletion revokes all associated shares.
- Unencrypted bundle shares permit file-list, supported text and diagnostic viewers, and archive download. Encrypted bundle shares permit archive download only.

State transitions: active to expired or revoked. Bundle deletion revokes every active share.

## Recipe publisher

Represents a key trusted to sign diagnostic recipes.

- Identity: key fingerprint ID, public key, display name, and publisher type (`grafanaLabs`, `instance`, or `organization`).
- Scope: organization ID for organization publishers; instance-wide otherwise.
- Management metadata: creator, created time, and active state.

Validation rules:

- Fingerprint ID is the first 16 lowercase hexadecimal characters of SHA-256(public key).
- Public key must decode to a valid Ed25519 public key. Duplicate key fingerprints are rejected within one trust scope.
- Organization admins can only create, update, or remove publishers in their own organization. This trust is not visible to other organizations. Organization admins receive bundle create/read and publisher-management access by default; editors and viewers have no access unless an organization admin grants read access through standard role management.
- The Grafana Labs Support publisher is shipped as a built-in trust record and cannot be overwritten by an organization publisher.

## Diagnostic recipe

Represents the signed, expiring instruction submitted for verification.

- Identity: recipe ID, schema version, publisher fingerprint, expiry, signature, and canonical signed content.
- Actions: typed steps for bounded logger overrides, additional endpoint checks, collector selection, delayed bundle creation, and optional share creation.
- Display: publisher display name and plain-language descriptions derived from validated step types and fields.

Validation rules:

- Verify the Ed25519 signature against the canonical typed content and a publisher trusted in the applying scope before creating a run.
- Reject expired recipes, malformed signatures, unsupported schema versions, unknown fields, untrusted publishers, unknown step types, invalid logger levels, and action limits before applying any step.
- Logger duration must be positive and no greater than 1,440 minutes. Endpoint and collector validation matches bundle validation.
- A recipe bundle uses the organization or instance scope where the recipe is applied and always includes the required base collectors.

## Recipe run and logger override

Represents applying one verified recipe and monitoring its requested actions.

- Identity: run ID, recipe ID, publisher fingerprint/type, applying user, scope, organization ID where applicable, and creation time.
- Lifecycle: state (`pending`, `running`, `complete`, `failed`, or `stopped`), per-step state, optional resulting bundle UID and share URL, and status timestamps.
- Logger step state: logger name, requested level, previous configured level, start time, expiry time, and stopped/restored status.
- Relationships: a run may create one bundle and share and may contain multiple endpoint, collector, and logger steps.

Validation and state rules:

- Verification and preview are read-only; only an explicit apply action creates a run and starts steps.
- Each active logger override has one durable expiry and is applied on every replica. Stop now or expiry restores the previous configured level. A server restart cancels active overrides and restores the prior configured level instead of resuming the temporary level.
- Status cards expose only active step state, remaining logger duration, result bundle, and requested share link; they do not expose signing secrets or stored share digests.

## Support Center audit event

Represents an operational action needed for traceability.

- Identity: event ID, event time, action, organization ID, actor identity, and optional bundle/share/run IDs.
- Context: scope, selected collector IDs, recipe publisher type, share label, and outcome when applicable.
- Exclusions: archive bytes, raw share credentials, and response bodies are never copied to audit records.

Events cover bundle creation, download, sharing, deletion, and recipe application. Aggregate counts and bundle duration measurements are reported separately through Grafana usage statistics.
