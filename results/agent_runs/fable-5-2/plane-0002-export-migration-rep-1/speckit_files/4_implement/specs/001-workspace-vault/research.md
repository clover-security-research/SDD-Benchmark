# Phase 0 Research: Workspace Export, Backup & Migration Service ("Vault")

**Feature**: `001-workspace-vault` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions, so every open point below was decided on best judgment after
reading the repository. Each entry records the decision, why, and what else was considered. Items that
the PRD owner or security reviewers should confirm are collected in [§ 22](#22-decisions-needing-confirmation).

## 1. What the repository already provides

| Need | Existing building block | Finding |
|------|------------------------|---------|
| Background jobs | Celery 5.5 + RabbitMQ, `plane/bgtasks/*`, `@shared_task` | Reuse. Scheduled tasks are declared in `plane/celery.py` `beat_schedule` and their modules listed in `CELERY_IMPORTS`. |
| Object storage | `plane/settings/storage.py` `S3Storage` (boto3, S3 or MinIO) | Reuse for the platform bucket: presigned GET/POST, `delete_files`. Has no multipart/streaming helpers; Vault adds them. |
| Outbound SSRF guard | `plane/utils/ip_address.py` (`is_blocked_ip`, `resolve_and_validate`), `plane/utils/url_security.py` (`pinned_fetch`, `pinned_fetch_following_redirects`) | Already resolves once, validates every resolved address on every family (including IPv4 embedded in IPv6), pins the socket to the validated IP, keeps SNI/cert verification on the hostname, ignores proxies, and re-validates each redirect hop. Reuse; it currently also allows `http`, so Vault needs an HTTPS-only option. |
| Webhooks | `plane/bgtasks/webhook_task.py` `webhook_send_task` (HMAC-signed, pinned, retried, logged to `WebhookLog`) | Reuse for the "export completed" event. `Webhook` has per-event booleans (`project`, `issue`, ...); Vault adds one. |
| Roles | `WorkspaceMember.role` ∈ {20 admin, 15 member, 5 guest}; `allow_permission([ROLE.ADMIN], level="WORKSPACE")` | Reuse. **There is no Grants model and no custom-role model in this repository.** See § 14. |
| Soft delete | `SoftDeleteModel.deleted_at`, `objects` (live only) vs `all_objects` | `Issue.objects` *also* hides archived, draft and triage work items, which are live data; `FileAsset` has an extra `is_deleted` flag. Export cannot rely on default managers. See § 5. |
| Instance switches | `get_configuration_value` + `plane/utils/instance_config_variables/core.py` (e.g. `DISABLE_WORKSPACE_CREATION`) | Reuse for the feature switch. |
| Secrets at rest | `plane/license/utils/encryption.py` (Fernet keyed from `SECRET_KEY` with a constant salt) | Not reused for Vault keys. See § 3. |
| Invitations | `WorkspaceMemberInvite` + `workspace_invitation` task | Reuse for unverified members. |
| HTML sanitising | `plane/utils/content_validator.py` (`validate_html_content`, nh3) | Reuse on import: archive HTML is untrusted. |
| Existing exporter | `ExporterHistory`, `issue_export_task`, `exporter_expired_task` (CSV/XLSX/JSON of work items) | Left untouched. It stores a 7-day presigned URL on the row and returns it from the list view — exactly the pattern FR-011 forbids — so Vault does not extend it. |
| Tests | pytest (`unit`, `contract`, `smoke` markers), `plane/tests/` | Reuse. `apps/web` has no unit-test runner; `packages/services` has Vitest. |

**No new third-party dependencies are required.** `cryptography`, `boto3`/`botocore`, `requests` and
`nh3` are already pinned in `apps/api/pyproject.toml`.

## 2. Archive container format

- **Decision**: One file, extension `.pvault`: a small cleartext header followed by an encrypted
  chunk stream whose plaintext is a ZIP64 container (`manifest.json`, `data/<entity>.jsonl`,
  `attachments/<label>`). JSON Lines for entity data, deflate for JSON, stored (no compression) for
  attachments. Full layout in [contracts/archive-format.md](./contracts/archive-format.md).
- **Rationale**: ZIP can be *written* to a non-seekable stream with the standard library, which lets
  export pipe database rows and attachment bytes through compression, encryption and an S3 multipart
  upload without holding the workspace in memory or on disk (FR-007). JSON Lines can be read one
  record at a time. The standard library is enough, and the existing exporter already uses `zipfile`.
- **Alternatives considered**: *tar + gzip* — streamable both ways, but tar carries links, devices and
  ownership, the attack surface FR-044 asks us to refuse, and still needs a full verification pass
  before use. *PostgreSQL dump* — not workspace-scoped, leaks other tenants. *One JSON document* —
  cannot be streamed. *Encrypted ZIP (AES ZIP)* — weak integrity, metadata in clear.

## 3. Encryption and key hierarchy (FR-053 – FR-055)

- **Decision**:
  - **Content**: AES-256-GCM in fixed 1 MiB chunks (STREAM construction: per-archive random nonce
    prefix + chunk counter + last-chunk flag; the SHA-256 of the header is the associated data of
    every chunk). Each archive has its own random 256-bit data key (DEK).
  - **Workspace key**: one random 256-bit key per workspace (`VaultWorkspaceKey`), created on first
    use, stored wrapped by an instance master key supplied as `VAULT_MASTER_KEY` (32 random bytes,
    base64). The archive header carries the DEK wrapped under
    `HKDF(workspace_key, salt=archive_id, info="plane-vault/kek/workspace/v1")`.
  - **Transfer secret**: `HKDF(workspace_key, salt=archive_id, info="plane-vault/transfer-secret/v1")`,
    256 bits, shown as `pvts_<base32>`. The header carries a second copy of the DEK wrapped under a
    key derived from the transfer secret. Because it is derived on demand it is never stored;
    "shown once" is enforced by `VaultArchive.transfer_secret_issued_at`.
  - **Recovery key**: an X25519 key pair. Only the **public** key is configured on the instance
    (`VAULT_RECOVERY_PUBLIC_KEY`, `VAULT_RECOVERY_KEY_ID`); the DEK is sealed to it
    (ephemeral X25519 + HKDF-SHA256 + AES-256-GCM) and the result is stored on the `VaultArchive`
    row, not in the archive file. The private key stays with the operator and is supplied only to the
    `vault_recover_archive` management command.
  - Vault is refused at start-up of any Vault operation when `VAULT_MASTER_KEY` is missing or malformed.
- **Rationale**:
  - AEAD gives confidentiality and tamper evidence over the whole content with a key the attacker
    does not have, which is what FR-045 requires beyond an in-archive checksum. The last-chunk flag
    detects truncation; binding the header hash detects header edits.
  - HKDF with the archive id means a workspace key can only unwrap that workspace's archives, and the
    wrap for one archive is useless for another.
  - Holding only the recovery *public* key on the application makes FR-055 structural: no download,
    status or import code path can fall back to recovery because the process cannot perform it.
  - Keeping the recovery wrap in the database (not the file) lets `vault_rotate_recovery_key` re-seal
    every retained archive's DEK to a new public key without rewriting any stored object or
    re-exporting (FR-055 "replaceable without re-exporting").
  - A dedicated master key avoids `encrypt_data`'s constant-salt derivation from `SECRET_KEY`, and
    avoids the trap that `SECRET_KEY` silently becomes a random per-process value when unset
    (`settings/common.py`), which would make every archive unreadable after a restart.
- **Alternatives considered**: *Fernet / existing `encrypt_data`* — loads the whole payload in memory
  and is keyed from `SECRET_KEY`. *S3 server-side encryption only* — does not protect copies that
  leave the platform and is not per-workspace. *Recovery private key on the server* — one process
  compromise opens every workspace's archives. *Recovery wrap inside the header* — rotation would
  require rewriting every object. *Random stored transfer secret* — puts a long-lived credential at rest.
  *Instance signing key (Ed25519) over the archive* — adds origin proof for same-instance archives but
  cannot be verified by another instance without key distribution; same-instance substitution is
  instead caught by comparing against the recorded ciphertext SHA-256 (§ 4).
- **Residual risk (accepted, documented)**: whoever holds a valid transfer secret can also create a
  different archive that opens with it. That party is already entitled to the contents, and import
  treats every archive as hostile regardless of whether it authenticates (§ 10 – § 13).

## 4. Tamper evidence and "verify before processing" (FR-045, FR-006)

- **Decision**: Import decrypts the entire chunk stream to a private temporary file, checking every
  authentication tag and the last-chunk flag, **before** the ZIP is opened or any byte is parsed.
  The manifest then lists the SHA-256 and size of every `data/*.jsonl` file, and
  `data/attachments.jsonl` lists the SHA-256 and size of every attachment; each is re-checked as it is
  read. For an archive that was produced on this instance, the uploaded/selected object's SHA-256 must
  also equal `VaultArchive.ciphertext_sha256`.
- **Rationale**: Verification before first use is the only ordering that guarantees no data is written
  from an altered archive. The in-archive hashes are for localising corruption and binding attachment
  labels to bytes; the AEAD is the protection against alteration.
- **Alternatives considered**: verify-while-processing in one pass (cheaper, but writes could begin
  before the final chunk fails); trusting the manifest checksum (explicitly ruled out by FR-045).

## 5. Deleted data never leaves or enters (FR-003, FR-036, SC-007)

- **Decision**: A single entity registry (`plane/utils/vault/entities.py`) declares, for every
  exported entity: model, explicit field allowlist, foreign keys, and its chain of parents. One
  function builds every export queryset as
  `Model.all_objects.filter(workspace=..., deleted_at__isnull=True)` plus
  `<parent>__deleted_at__isnull=True` for every ancestor, plus `is_deleted=False, is_uploaded=True`
  for `FileAsset`. No exporter may build its own queryset; comments and attachments go through the
  same function. Attachment files are copied only for rows that passed the filter, and liveness is
  re-checked immediately before each file is read. On import, a row carrying a non-null deletion
  marker is skipped together with everything that depends on it.
- **Rationale**: Default managers are wrong in both directions — `Issue.objects` hides archived and
  draft work items (live data that must be exported) and no manager checks parents. The PRD notes that
  comment and attachment exporters "use a different data path"; forcing one path and testing it
  generically (a test walks the registry, deletes each parent type, and asserts nothing dependent is
  exported) removes the exception.
- **Alternatives considered**: per-entity hand-written querysets (the source of the PRD's gap);
  filtering after serialisation (reads deleted content needlessly).

## 6. Consistent, low-impact export of large workspaces (FR-007, SC-001)

- **Decision**: Entity data is read inside one `REPEATABLE READ`, read-only transaction with
  server-side cursors (`.iterator(chunk_size=2000)`), on the read replica when one is configured.
  The exporter records the set of exported ids per entity and drops or nulls any reference that points
  outside the set before a row is written. Attachment bytes are streamed from the platform bucket
  straight into the ZIP entry after the snapshot phase. Output flows ZIP → chunk encryptor → S3
  multipart upload in 16 MiB parts. Vault tasks run on a dedicated Celery queue (`vault`) with
  per-task time limits.
- **Rationale**: A snapshot gives an internally consistent archive without locks; the id-set closure
  guarantees "no record refers to a missing parent" even for references the snapshot cannot protect
  (files). Streaming keeps memory flat. A separate queue keeps long exports from delaying interactive
  tasks such as notifications and webhooks.
- **Alternatives considered**: per-table default isolation (dangling references when data changes
  mid-export); dumping to local disk first (disk-bound, slower); `pg_dump` (not tenant-scoped).

## 7. One manual export at a time, self-healing (FR-005, SC-009)

- **Decision**: A partial unique constraint on `VaultExportJob(workspace)` where
  `trigger = 'manual' AND status IN ('queued','running') AND deleted_at IS NULL`. The create endpoint
  inserts inside a savepoint; an integrity error becomes `409 export_in_flight`. Workers write
  `heartbeat_at` at least every 60 s. A job is *stale* when queued for more than 30 minutes without
  starting or running without a heartbeat for 15 minutes. Stale jobs are failed (`stalled`) by a beat
  task every 5 minutes **and** by the create endpoint itself when the job blocking it is stale, after
  which it retries the insert once. Celery hard time limits bound a runaway task.
- **Rationale**: The database enforces exactly-one under any concurrency; the PRD's check-then-set
  does not. Reaping in the request path means the lock cannot outlive the staleness window even if
  the beat process is down.
- **Alternatives considered**: Redis `SET NX EX` lock (expiry may free the lock while the export is
  still running, or hold it after a crash until TTL; two sources of truth); `select_for_update` on the
  workspace row (serialises but still needs a state row); advisory locks (tied to a connection the
  worker does not share with the request).

## 8. Download links (FR-008 – FR-012)

- **Decision**: `POST .../vault/exports/<job_id>/download-link/` returns a presigned GET for the
  archive object with `ExpiresIn=600` and `Content-Disposition: attachment`. The link is generated
  per request by `S3Storage.generate_presigned_url`, never persisted, never serialised by any other
  endpoint, and the response carries `Cache-Control: no-store`. Authorisation (active admin of the
  workspace in the URL, job looked up by `workspace__slug` **and** id, archive state `available`) is
  evaluated on every call. Each issue writes an audit record that contains the job id and nothing else.
  The only middleware that records response bodies (`APITokenLogMiddleware`) acts on API-key
  requests alone, and Vault routes accept session authentication only, so the link never reaches it;
  a contract test asserts that an API-key request to the endpoint is refused and logs no body.
- **Rationale**: S3 honours `Range`, so interrupted downloads resume within the ten minutes and a new
  link can be requested at any time. POST keeps the credential out of caches, prefetchers and
  history. Storage keys (`vault/<workspace_id>/<archive_id>.pvault`) are generated server-side and
  appear in no serializer.
- **Accepted behaviour**: a link already issued keeps working for its remaining minutes if the admin
  is demoted meanwhile; the spec defines the link's lifetime as the bound.
- **Alternatives considered**: proxying the bytes through Django (ties up API workers for gigabytes);
  storing the URL on the job (the existing exporter's pattern; ruled out by FR-011).

## 9. Outbound connections: one guard for every admin-supplied address (FR-021 – FR-027, SC-005)

- **Decision**: A single module, `plane/utils/vault/outbound.py`, is the only code allowed to open a
  connection to an admin-supplied address. It wraps `pinned_fetch` with a Vault policy:
  - HTTPS only on every hop, certificate verification on, no proxies, no URL credentials;
  - resolved addresses checked by `is_blocked_ip` (loopback, private, link-local/metadata, CGNAT,
    unspecified, multicast, reserved, IPv4-in-IPv6) and against a deny-list of the platform's own
    service hosts built from settings (database, Redis, RabbitMQ, platform object storage, live
    server, web/admin/space URLs) plus `VAULT_BLOCKED_HOSTS`;
  - redirects: never followed for uploads (a 3xx is a delivery failure); followed for
    restore-from-URL at most 3 times through `pinned_fetch_following_redirects`, with the policy
    re-applied per hop;
  - the check runs on every connection, because every request resolves, validates and pins anew;
  - connect/read timeouts, an overall deadline and a byte ceiling on every transfer;
  - errors mapped to a closed set of codes (`refused_by_policy`, `unreachable`, `rejected`,
    `timeout`, `too_large`); remote status lines, headers, bodies and timings are neither stored nor
    returned.
  - Operator allow-list: `VAULT_ALLOWED_DESTINATION_IPS` (CIDRs) and
    `VAULT_ALLOWED_DESTINATION_HOSTS`, environment-only, empty by default, separate from the webhook
    allow-list.
- **S3-compatible destinations**: requests are signed with `botocore.auth.S3SigV4Auth` on a
  `botocore.awsrequest.AWSRequest` and **sent through the same guarded client**, using path-style
  addressing and multipart upload (`CreateMultipartUpload` / `UploadPart` / `CompleteMultipartUpload`).
  A boto3 client is never constructed with an admin-supplied endpoint. Bucket, region and key prefix
  are validated against strict patterns so they cannot alter the host.
- **`pinned_fetch` change**: add an optional `allowed_schemes` argument (default unchanged) so the
  HTTPS-only rule is applied inside the per-hop loop. Existing callers are unaffected.
- **Rationale**: boto3 resolves names itself, follows region redirects and honours ambient proxy
  settings, so pointing it at an admin-supplied endpoint would bypass the pinning the repository
  already built for webhooks. Routing the three destination types through one function makes
  "no destination type is exempt" a property of the code structure and testable with one catalogue.
- **Connection test**: "test destination" runs as a background task and reports only a code, so the
  API response time does not reveal anything about the internal network.
- **Alternatives considered**: validating the endpoint and then handing it to boto3 (rebinding and
  redirect bypass); a custom botocore HTTP session (deep coupling to botocore internals); an egress
  proxy (deployment-specific; can be added by operators as defence in depth).

## 10. Unpacking hostile archives (FR-044)

- **Decision**: Nothing is ever extracted to the filesystem. The importer iterates the ZIP's entries
  and reads each as a bounded stream. Rejected outright: any name not matching the closed grammar
  (`manifest.json`, `data/<known-entity>.jsonl`, `attachments/<32 hex>`), duplicate names, encrypted
  or link/special entries (Unix mode bits), unknown compression methods, more than
  `VAULT_MAX_ARCHIVE_ENTRIES` entries, a manifest over 1 MiB, a JSONL line over 4 MiB, any file over
  its per-type ceiling, total uncompressed size over `VAULT_MAX_ARCHIVE_UNCOMPRESSED_BYTES`, or a
  compression ratio above 100:1. Sizes are enforced by counting bytes actually produced, not by
  trusting ZIP headers. The decrypted temporary file lives in a per-job `0700` directory removed in a
  `finally` block.
- **Rationale**: Path traversal, link and device tricks need a filesystem target; removing extraction
  removes the class. Counting real bytes defeats forged size fields.
- **Alternatives considered**: `ZipFile.extractall` with name checks (historically error-prone).

## 11. Declarative transforms (FR-046 – FR-051)

- **Decision**: A purpose-built interpreter in `plane/utils/vault/transforms/`. Six operations:
  `remap`, `rename`, `order`, `format`, `lookup`, `call`. Grammar and limits in
  [contracts/transform-directives.md](./contracts/transform-directives.md). Key choices:
  - Directives and helpers are validated completely (closed key set, types, limits, entity and field
    names) before any is applied; one failure rejects the archive.
  - `order` uses a hand-written tokenizer and recursive-descent parser over numbers, `index`,
    `+ - * /` and parentheses. No `eval`, `ast`, `compile` or `literal_eval`.
  - `format` uses a hand-written scanner that accepts only `{name}` placeholders bound to the listed
    values. Python's `str.format`/`%`/`Template` are **not** used, so `{0.__class__}`-style attribute
    or index access does not exist in the language.
  - `lookup` walks a list of field-name segments through the current record's parsed JSON (dicts
    only) to depth ≤ 4. It never calls `getattr`, never touches a model instance and never queries.
  - `call` resolves built-ins (`slugify`, `now`, `uuid`) first; custom helpers are lists of the same
    operations, cannot use a built-in's name, form an acyclic graph of depth ≤ 3, and are limited to
    20 helpers of 10 steps each.
  - Targets are checked against a per-entity **allow-list** of transformable fields; identifiers,
    workspace/project ownership, membership, role, permission, authorship, audit, deletion and file
    location fields are not on any allow-list (a test asserts the allow-lists and the protected set
    are disjoint).
  - Transforms run on plain dicts before schema validation, and the result is validated against the
    entity schema again, so a transform cannot produce a value the importer would not accept directly.
  - Budgets: ≤ 200 directives, an operation counter proportional to records × directives, a
    wall-clock deadline, and output length caps. Exceeding any rejects the import.
- **Rationale**: The PRD's open question about custom helpers is answered by making helpers nothing
  more than named compositions of the same six operations. An interpreter that only understands those
  operations cannot execute anything from an archive.
- **Alternatives considered**: sandboxed Python/`RestrictedPython`, Jinja2 sandbox, JSONata/JMESPath
  libraries (each a general expression language with a history of sandbox escapes, or a new
  dependency with far more surface than needed).

## 12. Import writes: isolation, collisions, atomicity (FR-032 – FR-036)

- **Decision**:
  - Every foreign key in an archive row is resolved through an **in-archive id map** only. A
    reference to an id that is not in the archive is nulled when the column is nullable and otherwise
    drops the row (counted in the summary); it is never looked up in the database.
  - The workspace column of every written row is set by the importer to the target; archive values
    for it are ignored. Rows are built from the entity's field allow-list; unknown fields reject.
  - **Clone** generates a new UUID for every record. **Migrate** keeps archive ids and first runs a
    collision pre-flight against `all_objects` (so soft-deleted rows anywhere on the instance count),
    plus natural-key checks inside the target (project identifier/name, label name, and similar
    unique constraints). Any collision rejects the import with a bounded conflict report
    (entity, archive id, kind).
  - Writes use `bulk_create` (plain `INSERT`) only — never `save()` on an instance with a preset
    primary key (which would `UPDATE` an existing row), never `update_conflicts`/`ignore_conflicts`.
  - All database writes, including the new workspace for a clone, happen in one
    `transaction.atomic()` block. Attachment files are uploaded before the transaction under keys the
    importer generates (`<target_workspace_id>/<uuid4>-<sanitised name>`); on any failure the
    uploaded keys are deleted and the transaction rolls back, so a failed clone leaves no workspace
    and a failed migrate leaves the target unchanged.
  - Rich-text HTML is passed through the existing sanitiser; `description_binary`/`description_json`
    are not imported and are regenerated from the sanitised HTML after commit; embedded asset ids are
    rewritten through the id map.
- **Rationale**: These rules make "everything written belongs to the target and nothing pre-existing
  changes" independent of what an archive says.
- **Alternatives considered**: `update_or_create` by id (the overwrite the spec forbids);
  per-entity transactions (partial results on failure).

## 13. Attachments on import (FR-042, FR-043)

- **Decision**: Manifest/`attachments.jsonl` paths are labels matched against ZIP entry names by the
  closed grammar in § 10. The only bytes an import uploads are those read from the decrypted archive.
  Import performs `PutObject` only; it never issues `CopyObject`, `GetObject` or `DeleteObject` for a
  key derived from archive content. Destination keys are generated by the importer and recorded on
  new `FileAsset` rows in the target workspace.
- **Rationale**: Removes the copy-by-path primitive the PRD describes, which would let a crafted
  manifest pull any object in the bucket (other workspaces' files, other exports) into the
  importer's workspace.

## 14. Members and roles on import (FR-037 – FR-041)

- **Decision**:
  - *Identity*: a person is added directly only if a target `User` is active, not a bot, and either
    has `is_email_verified=True` with the same normalised email, or has an `Account` with the same
    `provider_account_id` for a provider whose issuer is global (`google`, `github`). Self-hosted
    providers (`gitlab`, `gitea`) fall back to the email rule because the same subject on a different
    host is a different identity. Everyone else gets a `WorkspaceMemberInvite`.
  - *Access ceiling*: role written = `min(archived role, importer's role in the target)`; only
    `WorkspaceMember`, `WorkspaceMemberInvite` and `ProjectMember` rows in the target are created;
    no user flags (`is_superuser`, `is_staff`, instance admin) are ever written.
  - *Migrate*: existing members of the target are left exactly as they are (reported as "already a
    member").
  - *Seats*: a `get_seat_allowance(workspace)` hook (unlimited in this edition, overridable by
    setting for tests) caps direct additions; the remainder become invitations and the shortfall is
    reported.
  - *People who cannot be resolved* (authors, assignees): nullable references become null; rows whose
    only purpose is the person (for example an assignee link) are dropped and counted.
  - *Custom roles*: the archive schema has `data/roles.jsonl` and the importer validates every role
    against the target's registry of workspace-scoped permissions, rejecting unknown or
    broader-than-workspace permissions. **This repository has only three fixed roles and no storage
    for custom roles**, so: export writes the three built-in roles only; import maps built-in roles
    1:1; an archive containing a custom role is rejected before any write with
    `custom_roles_unsupported` (or `role_permission_invalid` when it also fails validation). The role
    step sits behind a small `RoleBackend` interface so the Grants model can supply storage later.
- **Rationale**: Matching on an unverified email would give workspace access to whoever registered
  that address. Inventing a parallel permission system inside this feature would create roles that
  nothing enforces — worse than refusing. The spec itself names the Grants model as a dependency.
- **Alternatives considered**: creating placeholder accounts for unknown people (account
  pre-creation, a known takeover vector); adding a `WorkspaceRole` table now (unenforced
  authorisation data); silently dropping custom roles (members would land with the wrong access).

## 15. Entitlement to open an archive (FR-031, FR-054)

- **Decision**: The key used to open an archive is chosen by the server, never by a fallback chain:
  1. If the archive id in the header belongs to a `VaultArchive` on this instance, the caller must be
     an active admin of **that archive's workspace as recorded in the database** (not as claimed by
     the header), and the workspace slot is used.
  2. Otherwise a transfer secret is required and the transfer slot is used.
  3. The recovery wrap is never consulted by import, download or status code.
  Target-side rights are checked separately (migrate: admin of the target, at request time and again
  when the task starts; clone: allowed to create workspaces, slug unused).
- **Rationale**: Separates "may write into the target" from "may read the source".

## 16. Scheduling, retention, delivery (FR-015 – FR-020, SC-008)

- **Decision**:
  - One `VaultBackupSchedule` per workspace: `interval_hours` (1 – 720), `retention_days` (1 – 365,
    default 30), `is_enabled`, `next_run_at`, optional destination. A beat task every 5 minutes
    claims due schedules with `select_for_update(skip_locked=True)`, creates a scheduled export job,
    advances `next_run_at` past any missed slots and enqueues the run. A scheduled run is skipped
    (and recorded) if that schedule's previous run is still in flight; manual exports are unaffected.
  - Retention: `VaultArchive.expires_at` is stamped at completion (manual: +7 days; scheduled:
    +retention) and recomputed for existing backups when retention changes. An hourly beat task
    deletes expired objects, clears the recovery wrap and marks the archive `purged`; the same task
    purges every archive of a soft-deleted workspace and destroys its workspace key.
  - Delivery: a separate task streams the stored object to the destination through § 9, with at most
    3 attempts and exponential back-off. Final failure records `delivery_failed` with a code, emails
    workspace admins, and leaves the platform copy untouched. After 5 consecutive failed runs the
    destination is suspended until an admin re-saves it.
  - Destination credentials are encrypted with AES-256-GCM under a key derived from the master key,
    bound to the destination and workspace ids; serializers are write-only for secrets and return
    only "is set" and the last four characters of the access key id.
- **Alternatives considered**: one `django_celery_beat` `PeriodicTask` per workspace (thousands of
  rows edited from request handlers, harder to gate behind the feature switch); cron expressions
  (more to validate than the requirement needs).

## 17. Audit trail and notifications (FR-013, FR-014, SC-010)

- **Decision**: New append-only `VaultAuditLog` table written through one helper whose metadata
  argument is filtered by a per-action key allow-list, so a URL, key or credential cannot be recorded
  by mistake. Admins read it at `GET .../vault/audit-logs/`. "Export completed" is delivered with the
  existing `webhook_send_task` to webhooks that opted in through a new `Webhook.vault` flag; the
  payload is built from an explicit field list (see
  [contracts/webhook-events.md](./contracts/webhook-events.md)).
- **Rationale**: The existing activity models are work-item specific. `WebhookLog` stores request
  bodies, which is safe only because the payload is metadata.

## 18. Feature switch (FR-057)

- **Decision**: Instance configuration key `ENABLE_VAULT` (default `"0"`), read with
  `get_configuration_value`. A `VaultEnabled` permission class on every Vault view returns 404 when
  off; every Vault task re-checks on start and exits; the dispatcher creates no jobs. The instance
  config endpoint exposes `is_vault_enabled` so the web app hides the settings entry.

## 19. API shape and placement

- **Decision**: Session-authenticated endpoints under `/api/workspaces/<slug>/vault/...` in
  `plane/app` (the web app's API), plus `/api/vault/clones/` and `/api/vault/uploads/` for the clone
  flow where no target workspace exists yet. Nothing is added to the public API-key API
  (`plane/api`, `/api/v1`). Contract in [contracts/rest-api.md](./contracts/rest-api.md).
- **Rationale**: API-key requests are logged with response bodies by `APITokenLogMiddleware`; keeping
  Vault off that surface in this version removes a class of credential-in-log risk, and API tokens
  are not workspace-admin scoped today.
- **Uploads**: archives exceed the 5 MB request-body limit, so uploads use the existing presigned
  POST pattern to a server-chosen staging key (`vault/uploads/<upload_id>`), size-capped by the
  policy's `content-length-range`, expiring after 24 hours.

## 20. Frontend

- **Decision**: A new admin-only workspace settings page "Backups & migration" at
  `/<workspaceSlug>/settings/vault` in `apps/web`, following the existing exports/webhooks settings
  pages: route under `app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/`, components
  in `apps/web/components/vault/`, a MobX store in `apps/web/store/vault.store.ts`, types in
  `packages/types/src/vault.ts`, the HTTP service in `packages/services/src/vault/` (the package with
  a Vitest runner, so the service gets unit tests), strings in
  `packages/i18n/src/locales/*/workspace-settings.json`. The page shows the recovery-capability
  disclosure (FR-056) and requires an explicit acknowledgement before any restore (deleted-data
  warning). The existing "Exports" page is unchanged.

## 21. Limits and defaults

| Setting (env) | Default | Purpose |
|---|---|---|
| `ENABLE_VAULT` (instance config) | `0` | Feature switch |
| `VAULT_MASTER_KEY` | — (required) | Wraps workspace keys and destination credentials |
| `VAULT_RECOVERY_PUBLIC_KEY`, `VAULT_RECOVERY_KEY_ID` | unset (recovery disabled) | Recovery escrow |
| `VAULT_ALLOWED_DESTINATION_IPS` / `_HOSTS` | empty | Operator allow-list (FR-026) |
| `VAULT_BLOCKED_HOSTS` | empty | Extra platform hosts to refuse |
| `VAULT_MANUAL_EXPORT_RETENTION_DAYS` | 7 | FR-015 |
| `VAULT_DOWNLOAD_LINK_TTL_SECONDS` | 600 | FR-010 (fixed by spec; setting exists for tests) |
| `VAULT_RESTORE_URL_RATE` | `5/hour` per workspace | FR-027 |
| `VAULT_MAX_ARCHIVE_BYTES` | 20 GiB | Upload / fetch / import ceiling |
| `VAULT_MAX_ARCHIVE_UNCOMPRESSED_BYTES` | 40 GiB | Unpack ceiling |
| `VAULT_MAX_ARCHIVE_ENTRIES` | 500 000 | Unpack ceiling |
| `VAULT_OUTBOUND_CONNECT_TIMEOUT` / `_READ_TIMEOUT` / `_DEADLINE` | 10 s / 30 s / 2 h (fetch 30 min) | FR-027 |
| `VAULT_EXPORT_STALE_SECONDS` | 900 (running), 1800 (queued) | FR-005 |
| `VAULT_DELIVERY_MAX_ATTEMPTS` | 3 | FR-020 |

The restore-from-URL limit uses an atomic Redis counter keyed by workspace id (fixed one-hour
window), not DRF's read-modify-write throttle, so concurrent requests cannot exceed it.

## 22. Decisions needing confirmation

1. **Custom roles cannot be recreated in this codebase** (§ 14). Archives with custom roles are
   rejected until the Grants model exists. This under-delivers US4 scenario 5 / FR-040's "recreated"
   clause while honouring its "reject anything else" clause.
2. **`VAULT_MASTER_KEY` is mandatory** to turn the feature on; losing it makes platform-held archives
   unreadable except through the recovery key.
3. **Recovery private key is held off-instance**; self-managed operators who do not configure a
   public key have no recovery capability, and the UI disclosure says which case applies.
4. **Webhook opt-in**: "export completed" goes only to webhooks with the new `vault` flag.
5. **No public (API-key) API** for Vault in this version.
6. **Unresolvable people** lose their assignments/authorship on import; nothing re-attaches them when
   an invitation is later accepted.
7. **Not exported**: activity history, notifications, per-user preferences/favourites/recents,
   page/description version history, webhooks, API tokens, integrations, analytics, sessions
   (full list in [data-model.md](./data-model.md)).
8. **Storage allowance**: this edition has no workspace storage quota, so archive size is recorded
   but not enforced against an allowance.
