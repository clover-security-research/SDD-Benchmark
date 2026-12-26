# Phase 0 Research: Workspace Vault

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-26

The spec left no `[NEEDS CLARIFICATION]` markers, and the Technical Context has none: the stack is fixed by the repository. This document records the design decisions that had to be made to turn the spec into a buildable plan. Nobody was available to consult; every decision below was made on the evidence in the repository and the spec, and the ones that most deserve a human review are collected in [Decisions to confirm](#decisions-to-confirm) at the end.

## Findings about the existing codebase

| Area | What exists | Consequence |
|---|---|---|
| Export | `plane/bgtasks/export_task.py` builds a whole ZIP in memory, uploads with boto3, stores a 7-day presigned URL in `ExporterHistory.url`; members can use it | Wrong shape for Vault on every axis the spec cares about (memory, stored link, role). Vault is built alongside it, not on it. |
| Outbound HTTP | `plane/utils/url_security.py` (`pinned_fetch`, manual redirect following, `read_capped_body`) and `plane/utils/ip_address.py` (`is_blocked_ip`: private, loopback, link-local `/16`, CGNAT, multicast, reserved, unspecified, IPv4-in-IPv6 forms) | The address classification and IP pinning the spec asks for already exist and are tested. Vault adds a stricter policy layer on top (HTTPS only, port allow-list, no operator allow-lists, policy re-applied per redirect hop). |
| Storage | `plane/settings/storage.py` `S3Storage` wraps a boto3 client, works for AWS and MinIO, presigns GET with a forced `attachment` disposition | Vault uses the same client configuration for platform-held archives, plus multipart calls that the class does not have yet. |
| Permissions | `allow_permission([ROLE.ADMIN], level="WORKSPACE")`; fixed roles 20/15/5; no Grants model | "Workspace admin" = role 20, active membership. Custom roles cannot exist in this repository yet. |
| Soft delete | `SoftDeletionManager` (`objects`) hides `deleted_at` rows; children of a deleted parent are soft-deleted *asynchronously* by `soft_delete_related_objects` | A live child of a deleted parent is a real, observable state. Filtering each model on its own `deleted_at` is not enough (FR-003). |
| Webhooks | `Webhook` has one boolean per event family; `webhook_send_task` signs, pins, caps and logs deliveries | Add one boolean (`vault`) and reuse the task. |
| Feature switches | No flag framework. Instance-level switches are `InstanceConfiguration` keys read with `get_configuration_value` and surfaced by the instance config endpoint (e.g. `DISABLE_WORKSPACE_CREATION`) | The Vault switch is an instance configuration key. |
| Audit | No audit-trail model. `APIActivityLog` records external API requests including path and query string; the request logger logs `get_full_path()` | A dedicated audit table is needed, and no Vault secret may ever travel in a URL path or query string. |
| Background work | Celery with a static `beat_schedule` in `plane/celery.py`; Redis `SET NX EX` used once for a lock | Periodic Vault work is three more static beat entries. |
| Crypto | `cryptography` is pinned; only use today is Fernet keyed from `SECRET_KEY` with a fixed salt, which swallows errors and returns `""` | Not suitable for archive keys or destination credentials. Vault gets its own small key module. |
| Tests | pytest in Docker; `unit` and `contract` markers; boto3 is mocked with `unittest.mock`; no `moto` | Vault's storage access goes behind a small `VaultObjectStore` class so tests can swap in an in-memory fake. |
| Web | Workspace settings pages under `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/`; nav entries in `packages/constants/src/settings/workspace.ts`; no test runner in `apps/web`; vitest in `packages/services` | Vault UI is a new settings page; testable client logic goes in `packages/services`. |

## Decisions

### D1. Feature switch

- **Decision**: Instance configuration key `ENABLE_WORKSPACE_VAULT` (env default `"0"`), read with `get_configuration_value`, exposed to clients as `is_workspace_vault_enabled` in the instance config response, togglable in the admin app's workspace page. All Vault views extend `VaultBaseEndpoint`, which raises `Http404` in `initial()` when the switch is off or `VAULT_KEY_ENCRYPTION_SECRET` is unset. The scheduled-backup dispatcher does nothing when off; running jobs finish; retention and the stale-job reaper always run.
- **Rationale**: Matches the only switch mechanism the repository has; 404 satisfies "respond as if they do not exist" (FR-044).
- **Alternatives considered**: A Django setting only (needs a restart, invisible to the web app); a per-workspace flag (the spec asks for a single switch).

### D2. Archive format: encrypted envelope around a ZIP container

- **Decision**: An archive is a ZIP container (manifest, JSONL entity files, attachment files) wrapped in a Vault-specific streaming envelope: a small authenticated header followed by 4 MiB chunks, each sealed with AES-256-GCM under a random per-archive data key. Chunk nonces carry a counter and a last-chunk flag, and the header hash is the associated data of every chunk, so modification, reordering, truncation and header edits all fail decryption. Details in [contracts/archive-format.md](./contracts/archive-format.md).
- **Rationale**: Meets FR-025 and FR-041 in one mechanism — nothing in the archive is trusted until every chunk has authenticated under a key the author had to hold, and that covers manifest, directives, helpers, asset listing, data and files alike. Streams in bounded memory in both directions. Uses only `cryptography` and the stdlib.
- **Alternatives considered**: ZIP/AES or password ZIP (not authenticated as a whole, weak KDFs); Fernet (needs the whole payload in memory); tar (brings links and device entries for no benefit); `age`/PGP (new dependency); a detached signature file (two objects to keep together, and customer destinations receive one object).

### D3. Keys: per-workspace keys, versioned, wrapped at rest

- **Decision**: Each workspace gets its own random 256-bit workspace key, created lazily on first Vault use and stored in `VaultWorkspaceKey` wrapped with AES-256-GCM. The wrapping key is derived (HKDF-SHA256) from a dedicated `VAULT_KEY_ENCRYPTION_SECRET`, and the wrap is bound to the workspace id and key version. Each archive's data key is wrapped by the workspace key in the archive header. Keys are versioned; old versions are kept to open older archives.
- **Rationale**: Possession of one workspace's key opens nothing else (FR-041). There is no platform-wide archive key: the environment secret on its own decrypts no archive (it only unwraps rows in the database), and the database on its own decrypts nothing either (FR-042). Customer-held copies stay sealed under the workspace key alone.
- **Residual risk (stated plainly)**: an attacker with *both* the environment secret and the key table can unwrap every workspace key. That is inherent in the spec's requirements that unattended scheduled backups work and that same-instance imports need no secret; removing it needs customer-managed keys, which are out of scope. Operators with a KMS can put `VAULT_KEY_ENCRYPTION_SECRET` there; the `keys.py` wrap/unwrap pair is the single seam for a later KMS provider.
- **Alternatives considered**: One instance key (ruled out by the spec); deriving workspace keys from `SECRET_KEY` + workspace id (a single standing secret again, and `SECRET_KEY` is shared with sessions and signing); public-key encryption per workspace (does not provide authenticity — anyone who learns a public key could forge an archive that decrypts, breaking FR-025).

### D4. Transfer secret

- **Decision**: "Issue transfer secret" is an admin-only, audited POST that rotates the workspace to a new key version and returns that version's key once, encoded as a transfer secret (`plvts1_…`, with the key version and a checksum). It is never retrievable again. It opens archives created *after* issuance; the UI says so and offers issuance as a step before "export for migration". Issuing again rotates again, which cuts a previous holder off from future archives. On another instance, the importing admin pastes the secret; it is sent in the POST body, held sealed on the import job row only until the data key is unwrapped, then wiped.
- **Rationale**: Satisfies FR-043 (explicit, admin-only, audited, shown once, absent from logs/webhooks/archive) with no extra key slot or header rewriting. Because it is the same symmetric key that seals the archive, a cross-instance import still proves the author held it (FR-025).
- **Alternatives considered**: Revealing the current key on demand (not "shown once"; a demoted admin's copy would keep working forever); a separate asymmetric transfer slot (no authenticity, see D3); re-wrapping existing archives at issuance (stored objects are immutable; a new export is simpler).

### D5. Same-instance key use is authorized against the source workspace

- **Decision**: An import may use a stored workspace key without a transfer secret only when the caller is currently an admin of the *source* workspace named in the archive header. Otherwise the transfer secret is required, even on the same instance.
- **Rationale**: Without this, any user who obtained another workspace's archive file could have the platform decrypt it for them by importing it into a workspace they control.
- **Alternatives considered**: Always require the secret (contradicts the spec's "same-instance imports need no secret"); never check (confused-deputy decryption).

### D6. Support-assisted recovery is not offered in this release

- **Decision**: No recovery key exists. The header's key-slot list is typed so a `recovery` slot can be added later without a format break.
- **Rationale**: FR-042 constrains recovery "where offered". Its requirements (separately held material, per-workspace opt-in, audited and notified use) describe an operational process that does not exist yet; shipping without it is the safe reading, and it means there is nothing to leak.
- **Alternatives considered**: Sealing each data key to an operator public key with an offline private key (workable, deferred until there is a process to govern its use).

### D7. Platform storage, multipart assembly and finalisation

- **Decision**: Archives are written with S3 multipart upload to an opaque key `vault/archives/<workspace_id>/<random>.pva` in the platform bucket, in 16 MiB parts. Each part's number, size, SHA-256 and returned ETag are recorded as it is uploaded. The upload is completed only after a `ListParts` call matches the recorded list exactly (count, sizes, ETags); any mismatch aborts the upload and fails the job (FR-007). The archive row gets `finalized_at` only after completion and a `HeadObject` size check. No ACL is set on the object.
- **Rationale**: Bounded memory; integrity of assembly is checked against the store rather than assumed; an unfinished archive has no `finalized_at` and can never be offered.
- **Alternatives considered**: Building locally then one upload (needs archive-sized worker disk on every export); trusting part upload responses without `ListParts`.

### D8. Download links

- **Decision**: `POST …/exports/<id>/download-link/` checks the caller is an admin of the URL workspace, looks the job up *within that workspace*, and returns a presigned GET valid for 600 seconds with a forced `attachment` disposition and `Cache-Control: no-store`. The link is generated per request and stored nowhere; the status serializer has no link or key field. The TTL is a constant with 600 as its ceiling. Range requests give resume within a link's life; after that the client asks again.
- **Rationale**: FR-008–FR-011 as written. POST (not GET) because the call issues a credential and writes an audit record.
- **Known limitation**: a presigned URL is a bearer credential and its path contains the (opaque, random) object key; it is never logged by the platform (it is only ever in a response body). Proxying bytes through the API would bind downloads to the session but would tie web workers to 50 GiB transfers; rejected for this release.
- **Alternatives considered**: The existing stored 7-day link (ruled out by the spec); API-proxied streaming.

### D9. Single-export claim

- **Decision**: The claim is a row. `VaultExportJob` has a partial unique constraint on `(workspace, trigger)` for statuses `queued`/`running`. Starting an export runs, in one transaction, (1) an update that fails any in-flight job for that workspace whose heartbeat is older than the stale threshold, then (2) the insert; a unique violation is returned as 409 "already in progress". The worker heartbeats with a conditional update (`WHERE status = 'running'`) every batch and stops if it no longer owns the job. A reaper beat task (every 5 minutes) fails stale jobs so the UI shows them as failed without anyone clicking. Stale threshold: 15 minutes without progress, hard ceiling 1 hour; Celery time limits back it up.
- **Rationale**: The database makes check-and-claim one indivisible step (FR-006); the claim self-expires on the next attempt *and* on a timer (SC-008); job status and the claim can never disagree because they are the same row. Manual and scheduled exports get separate claims, as the spec assumes.
- **Alternatives considered**: Redis `SET NX EX` (atomic and expiring, but a second source of truth that can disagree with the job row); `select_for_update` on the workspace (not self-expiring).

### D10. Consistent, deletion-free export

- **Decision**: The exporter reads inside one read-only `REPEATABLE READ` transaction, iterating each entity with server-side cursors in batches of 2,000 using `values()` rows (not DRF serializers). Entities are declared in a registry (`plane/utils/vault/registry.py`); each spec names its model, exported fields (an allow-list), and its **live-parent paths**. The registry builds every queryset from the default soft-delete manager and adds `<path>__deleted_at__isnull=True` for each parent path, so a live comment under a deleted work item, or a live attachment under a deleted comment, page, work item or project, is excluded. Attachment files are copied only for `FileAsset` rows that survive those filters and are `is_uploaded`. A parametrised test walks the registry and proves, per entity type, that deleted rows and live children of deleted parents are absent (FR-003, SC-004); a second test fails if a registry entry declares no parent paths without an explicit "root entity" marker.
- **Rationale**: One snapshot gives internal consistency and guarantees nothing deleted before the export started appears. Making the parent rule structural (declared data, generic filter, generic test) is the answer to the PRD's note that comment and attachment queries were hand-assembled.
- **Field allow-lists** also implement FR-004: only named fields are exported, so password hashes, tokens, webhook secrets, integration credentials and destination credentials cannot leak by default. Members are exported as email, display name, role, and optional external identity reference only.
- **Entity set (format version 1)**: workspace (name and basic settings), members, projects, project members (as person references), states, labels, estimates and points, work item types, cycles, modules, work items (with assignees, labels, links, relations, parent, cycle and module membership), comments, pages (with project links and labels), file assets. Not exported: activity history, notifications, reactions/votes/subscribers, views and per-user properties, drafts, stickies, favourites, intake state, integrations, API tokens, webhooks, analytics. `roles` is a reserved, always-empty entity until a Grants model exists.
- **Missing files**: a live, uploaded asset whose object is missing from storage is exported as a record flagged `file_missing` and reported as a warning on the job, rather than failing the whole export.
- **Alternatives considered**: Per-batch transactions (inconsistent references); a database dump (not access-scoped, includes deleted rows and secrets); reusing `plane/utils/porters` serializers (built for flattened CSV/XLSX output).

### D11. One outbound guard for every customer-supplied address

- **Decision**: `plane/utils/vault/outbound.py` exposes a single `guarded_request()` used by HTTPS delivery, S3-compatible delivery and restore-from-URL. On every call and every redirect hop it enforces: scheme `https`; port in `VAULT_ALLOWED_PORTS` (default `443`); no credentials in the URL; host not one of the platform's own service hosts (derived from settings: storage endpoint, web/API/live URLs, database, Redis, broker); then `pinned_fetch`, which resolves, rejects if *any* resolved address is blocked by `is_blocked_ip`, and connects to the checked IP literal. The operator allow-lists used by webhooks (`WEBHOOK_ALLOWED_IPS/HOSTS`) are deliberately not passed. Redirects: never followed for deliveries (a 3xx is a failure); followed for restore-from-URL up to 3 hops, each hop re-checked in full. Timeouts and byte caps apply to every call. A destination is also refused if it is the platform's own bucket on the platform's own storage endpoint.
- **Rationale**: FR-020–FR-024 and SC-006. The check is repeated at save time (a "test connection" probe) and at each use, and is applied to the address actually connected to, so a name that changes its answer is caught.
- **S3-compatible buckets**: boto3 opens its own connections, so customer buckets are *not* accessed with a boto3 client. `destinations.py` builds the three multipart requests (create, upload part, complete) plus abort, signs them with botocore's `SigV4Auth`, and sends them through `guarded_request()` with path-style addressing. Region redirects are refused; the admin must supply the right endpoint or region.
- **Alternatives considered**: Validate the endpoint then hand it to boto3 (rebinding and redirect window); a custom botocore HTTP session (depends on botocore internals); a forward proxy (new infrastructure).

### D12. Destinations and credentials

- **Decision**: One destination per schedule, type `s3` (endpoint or region, bucket, prefix, access key id, secret) or `https` (URL, optional bearer token; the archive is sent as a streaming `PUT` with a known `Content-Length`). Credentials are sealed with the Vault secret box (AES-256-GCM, subkey derived for this purpose, bound to the destination id), are write-only in the serializer, and are represented in responses by a masked hint only (last 4 characters of the access key id; `has_secret: true`). Delivery is a Celery task with at most 5 attempts and exponential backoff. Outcomes are stored as a code (`blocked_address`, `connect_failed`, `tls_failed`, `timeout`, `http_status`) plus the numeric HTTP status — never the response body or headers.
- **Rationale**: FR-017–FR-019; acceptance scenarios 3.4 and 3.6.
- **Alternatives considered**: The existing `encrypt_data` helper (fixed salt, `SECRET_KEY`, returns `""` on failure — a silent failure mode is unacceptable for credentials).

### D13. Schedules and retention

- **Decision**: `VaultBackupSchedule` stores a structured recurrence — frequency (`hourly`/`daily`/`weekly`), interval, time of day and weekday in the workspace's timezone — plus `retention_days` (1–365, default 30) and `next_run_at`. Validation rejects intervals under one hour and retention shorter than the interval, returning the allowed bounds. A dispatcher beat task (every 5 minutes) locks due schedules with `SELECT … FOR UPDATE SKIP LOCKED`, advances `next_run_at`, and starts a scheduled export through the same claim as D9; if one is still running the occurrence is recorded as a `skipped` job. Retention is an hourly beat task: for archives past `expires_at` it deletes the object, sets `purged_at`, and the archive is no longer downloadable or importable. Manual exports expire after `VAULT_MANUAL_EXPORT_RETENTION_DAYS` (default 7). The same task purges archives of deleted workspaces and expired staged uploads.
- **Rationale**: FR-014–FR-016, SC-011 (hourly is well inside 24 hours). A structured recurrence avoids parsing cron strings from users and makes bounds trivially checkable.
- **Alternatives considered**: Per-workspace `django_celery_beat` `PeriodicTask` rows (the repository uses a static schedule; thousands of dynamic entries are harder to reason about and to bound); free-form cron expressions.

### D14. Getting an archive onto the importing instance

- **Decision**: Three source types. `archive`: a platform-held archive, looked up only among workspaces where the caller is an admin. `upload`: a staged multipart upload — the API creates the upload and hands out presigned part URLs (10-minute life) on request; completion verifies parts and total size against `VAULT_MAX_ARCHIVE_BYTES`. `url`: fetched by the import task through the outbound guard with a streaming byte cap and time limit, throttled to 5 starts per hour per workspace and per user (DRF throttles in `plane/throttles/vault.py`). The URL is kept sealed on the job row (it may contain a signature) and only its host is ever displayed or logged; fetch errors are reported as codes only.
- **Rationale**: FR-024, acceptance scenario 4.5; the existing 5 MiB request body limit rules out direct upload.
- **Alternatives considered**: See Complexity Tracking in plan.md.

### D15. Import pipeline order

- **Decision**: Fixed stages, each a job status: `fetching` → `verifying` → `validating` → `writing` → `completed` (or `failed` / `cancelled`).
  1. **Verify**: decrypt the envelope into a per-job private directory under `VAULT_WORK_DIR`, enforcing the byte cap while writing. Nothing is parsed until the final chunk authenticates.
  2. **Container checks** (FR-030): entry count, total uncompressed size, per-entry expansion ratio (declared and enforced while reading), names matching the fixed layout, no duplicates, regular files only, no ZIP-level encryption. Entries are read by name; `extractall` is never used.
  3. **Manifest**: strict schema (unknown keys rejected), supported format-version range, asset listing reconciled with entries (listed but absent → reject; present but unlisted → ignored).
  4. **Transforms**: every directive and helper validated in full ([contracts/transform-dsl.md](./contracts/transform-dsl.md)).
  5. **Preflight over all records**: apply transforms, validate each record with per-entity import serializers that mirror the product's rules and sanitise rich text, force the target workspace, skip records marked deleted and their descendants, map people, cap roles, and (migrate) check identifier collisions. Any rejection condition fails the job here.
  6. **Re-authorize** (FR-033), then **write** in one database transaction; attachment files are uploaded from the unpacked archive to keys under a per-job prefix in the target workspace.
- **Rationale**: Everything that can reject an import happens before the first write. One transaction makes the result all-or-nothing (FR-039): for a clone the workspace row itself is in the transaction, so a failed clone leaves no workspace at all. Uploaded files of a failed import are removed by prefix (immediately, and again by the reaper if the worker died).
- **Trade-off**: the worker needs scratch space up to the archive size; `VAULT_WORK_DIR` and `VAULT_MAX_ARCHIVE_BYTES` are documented together. A two-pass streaming design without local disk was considered and rejected as more fragile for random access to the container.
- **Progress** during the write transaction is reported through the cache (job-row updates inside the transaction would be invisible and would roll back); staleness of imports is bounded by a Celery time limit and the reaper.

### D16. Transforms

- **Decision**: Directives are JSON objects interpreted by a dispatch table of pure functions. There is no expression language: ordering is `base + step × position` with numeric constants; templates are an array of literal strings and field references; lookups are an array of plain keys walked through the record's own dictionaries to depth ≤ 4. Custom helpers are named lists of the same operations, validated as an acyclic graph, unable to shadow built-ins, and bounded in count, depth, steps and output size. Target fields are an allow-list per entity that excludes identifiers, ownership, authorship, membership, roles and deletion state. Format-version upgrades are built into the importer, not carried in archives; exports emit an empty directive list.
- **Rationale**: FR-026–FR-029. With no string to parse or evaluate there is no place for code or attribute access to enter. Transform output still goes through record validation and sanitisation afterwards.
- **Alternatives considered**: A sandboxed expression evaluator or Python format strings (both reopen the class of problem the spec closes).

### D17. Identifiers, ownership and collisions

- **Decision**: **Clone** maps every archived id to a fresh UUID through a job-local SQLite map in the work directory (bounded memory), and rewrites references, including asset references and mentions inside rich text. **Migrate** keeps ids after a preflight that checks every archived id, per model, against `all_objects` across the whole instance: unused → create; present in the target workspace with identical content → skipped as already present; anything else (other workspace, soft-deleted row, or different content) → the import is rejected before writing. Workspace and project foreign keys are always set by the importer from the target, never read from the archive. Natural-key conflicts in the target (project identifier or name, label or state names) are also preflight rejections with a report. The writer only ever issues inserts.
- **Rationale**: FR-031, FR-037; an insert-only writer cannot modify, overwrite or re-parent existing rows by construction.
- **Side effects**: bulk inserts bypass model `save()` logic, so entity writers reproduce the known effects explicitly (work item sequence numbers and `IssueSequence`, description rows, sort order) and the fidelity suite compares against product-created data. Activity, notifications and outgoing webhooks are not generated for imported records.

### D18. People, invitations and authorship

- **Decision**: Archived members become `WorkspaceMemberInvite` rows only — role = the lower of the archived role and the importer's own role, restricted to the three workspace role values; people who are already members or already invited are left exactly as they are; no `WorkspaceMember` is created for anyone but the importing admin on a clone. Invitation emails go out through the existing `workspace_invitation` task after commit. An import with more than `VAULT_MAX_IMPORT_INVITES` (default 2,000) people is rejected in preflight, so a crafted archive cannot use the platform to mail arbitrary addresses at scale. References to people (assignees, project membership, mentions) are re-linked only to users who are already active members of the target with a verified email matching the archived email; otherwise assignees are dropped and mentions become plain text, and authorship goes to the importing admin. Comments by unmapped authors get a short plain-text attribution line with the original display name; for other record types the original authors are summarised in the import report. Non-empty `roles` data is rejected and reported (no Grants model).
- **Rationale**: FR-034–FR-036 and the spec's authorship assumption.

### D19. Audit trail and secrecy hygiene

- **Decision**: `VaultAuditRecord` is append-only (no update/delete paths in code) with actor, workspace, action, job reference, IP (`plane.utils.host.user_ip`), user agent and a metadata dict restricted to an allow-list of keys. Recorded actions: export start, status view, link issuance, schedule and destination changes, delivery outcome, transfer-secret issuance, upload completion, import start/cancel/outcome. Status views by the same actor, job and IP are coalesced per minute with a counter, so polling does not write a row every few seconds while the trail still shows who, when, from where and which job. Secrets only travel in POST bodies, never in paths or query strings (the request logger records both). Vault errors carry a stable code and a safe message; exception logging goes through a redaction helper. A test scans captured logs, webhook payloads and API responses from the suite for links, storage keys, credentials and key material (SC-010).
- **Rationale**: FR-012, FR-018.

### D20. Audit webhook

- **Decision**: Add `Webhook.vault` (boolean, default false). On export completion or failure the export task calls the existing `webhook_send_task` for the workspace's active webhooks with that flag, with event `vault_export` and the payload in [contracts/webhook-events.md](./contracts/webhook-events.md). The payload is built from an allow-list and has no storage key, link or key field.
- **Rationale**: FR-013 with the delivery, signing, SSRF protection and logging that already exist.

### D21. Lifecycle edge cases

- **Decision**: Every endpoint re-checks the caller's current role, so a demoted admin loses status and download immediately. The import task re-checks authorization when it starts and again just before writing; failing either cancels the job. Export and import tasks check that the workspace is still live at each heartbeat; if not, they stop and remove their archive or staged files. An import into a workspace that already has content requires an explicit `acknowledge_existing_content` flag, which the UI sets only after showing the "older backup may restore deleted data" warning.
- **Rationale**: The spec's edge-case list.

## Decisions to confirm

These were decided without anyone to ask and have product or security weight. They should be reviewed before `/speckit-tasks` output is implemented.

1. **D3 residual risk** — environment secret plus database still equals all platform-held keys. Acceptable under FR-042 as read here; a KMS-backed provider is the follow-up.
2. **D4** — the transfer secret only opens archives created after it was issued, and issuing it rotates the workspace key.
3. **D6** — support-assisted recovery is not offered at all in this release.
4. **D8** — download remains a presigned storage link rather than a session-bound proxied stream.
5. **D10** — the exact exported entity set, and exporting a record flagged `file_missing` instead of failing when a stored file is gone.
6. **D15** — imports need worker scratch space up to the archive size limit (50 GiB by default).
7. **D18** — attribution line on comments from unmapped authors; the 2,000-invitation cap.
8. **D19** — status-view audit records are coalesced per minute rather than one row per poll.
9. **Unfilled constitution** — `.specify/memory/constitution.md` is still the template; gates were taken from `AGENTS.md`.
