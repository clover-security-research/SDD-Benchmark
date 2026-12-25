# Research: Workspace Vault

**Date**: 2026-12-25 | **Plan**: [plan.md](./plan.md) | **Spec**: [spec.md](./spec.md)

Findings come from reading this repository at `18bdefae3`. Items marked *verified by running* were also executed against the pinned dependency versions.

## A. Repository facts that shape the design

| # | Finding | Consequence |
|---|---|---|
| F1 | No Celery result backend is configured (`plane/settings/common.py`). | Chords and groups with callbacks cannot be used. Multi-part work runs inside one task. |
| F2 | Tasks acknowledge early (Celery default), so a task whose worker dies is lost. | Every job needs a heartbeat and a reaper. |
| F3 | `State.objects` hides triage states. `Issue.issue_objects` hides archived, draft and triage items, and items of archived projects. | Export must not use default or named managers. |
| F4 | Deleting a parent soft-deletes children in a background task (`plane/bgtasks/deletion_task.py`). Files also carry `is_deleted`, and one legacy route sets only that. | A record's own `deleted_at` is not enough to decide that it is live. |
| F5 | `hard_delete` removes the rows of any model with `deleted_at` after 60 days. It never deletes stored objects. | Object cleanup needs a record that survives those deletes. Audit entries must not have `deleted_at`. |
| F6 | `manage.py update_bucket` writes a bucket policy making existing objects in the uploads bucket **publicly readable**. | Archives must not share that bucket. |
| F7 | `WorkSpaceAdminPermission` also admits members. | Vault never uses it. |
| F8 | `encrypt_data` derives its key from `SECRET_KEY` with a fixed salt and returns `""` on failure. `SECRET_KEY` falls back to a random value. | Not usable for archive keys or destination credentials. |
| F9 | `get_client_ip` trusts the leftmost `X-Forwarded-For` value, which clients control. | Audit needs a proxy-aware address. |
| F10 | `pinned_fetch` pins the checked address and never follows redirects, but it allows plain HTTP and retries the same `data` object on each resolved address. | It needs an HTTPS-only option and a rewindable body. |
| F11 | `is_blocked_ip` does not block `192.88.99.0/24` or `192.0.0.9`. *Verified by running.* All other special ranges tested are blocked. | Add `192.88.99.0/24` and `192.0.0.0/24` to the blocked list. |
| F12 | The proxy caps request bodies at `FILE_SIZE_LIMIT` (default 5 MiB), including uploads to MinIO. | Browser uploads of archives must be multipart. |
| F13 | `Page.owned_by`, `Cycle.owned_by` and `IssueView.owned_by` cannot be null. | Content whose owner is not in the target needs a stand-in owner. |
| F14 | Invitations are accepted through two code paths in `plane/app/views/workspace/invite.py`. | Both must trigger ownership claiming. |
| F15 | The live server rebuilds a page from its HTML when `description_binary` is empty (`apps/live/src/extensions/database.ts`). | Import can discard untrusted binary content. |
| F16 | `APITokenLogMiddleware` stores request and response bodies for API-key requests. | Vault endpoints accept sessions only; otherwise secrets would be logged. |
| F17 | `bulk_create` overwrites `created_at`; `bulk_update` does not. *Verified by running (Django 5.2.17).* | Original timestamps are restored with `bulk_update`. |
| F18 | `IS_SELF_MANAGED` is hard-coded to `True`. | Cloud builds must override it; Vault reads it to reject internal allowlists. |
| F19 | `apps/web` has no test runner; `packages/services` has vitest. | Testable client logic goes in `packages/services`. |

## B. Decisions

### R1. Archive container and encryption

**Decision**: A `.plane` file is a small plaintext header, a body of AES-256-GCM segments, and a trailer. The decrypted body is a ZIP. A random data key (DEK) is used for one archive only and is wrapped in one or more header slots: the workspace key, and optionally the transfer secret. Segments use a counter and a final-segment flag, so reordering and truncation are detected. See [contracts/archive-format.md](./contracts/archive-format.md).

**Rationale**: `cryptography` is already a dependency. Fixed-size segments allow streaming writes, ranged reads and constant memory. Encryption ran above 5 GB/s in a local check, so it is not the bottleneck. Writing a ZIP to a non-seekable stream works. *Verified by running.*

**Alternatives considered**: Fernet (whole file in memory); password-protected ZIP (weak, exposes names); `age` or Tink (new dependencies); tar (no random access to attachments).

### R2. Proving who made an archive

**Decision**: The trailer carries an **origin MAC** over the header and the digest of the encrypted body, keyed from the workspace key. An import that relies on the caller's rights in the source workspace requires a valid origin MAC. Without one, the archive can only be opened with its transfer secret and is treated as having an **unproven source**.

**Rationale**: Anyone holding the transfer secret can recover the DEK, and could then re-encrypt altered content while leaving the workspace slot intact. Without a separate MAC, that forgery would open as a genuine platform archive and satisfy FR-029 and FR-049. The MAC key never leaves the server.

**Alternatives considered**: Relying on authenticated encryption alone (forgeable as described); comparing with the digest in the database (lost once the archive record expires, though customer-held copies must still import).

### R3. Keys

**Decision**: Envelope encryption. A key provider wraps each workspace's versioned 256-bit key: AWS KMS on Cloud, or `VAULT_MASTER_KEYS` from the operator elsewhere. Purpose-specific keys are derived with HKDF. Vault stays unavailable if no provider is configured. Destination credentials are encrypted by the same provider and bound to their destination ID.

**Rationale**: Meets FR-054. Rotation adds a version and keeps old ones for decryption. `boto3` already supports KMS.

**Alternatives considered**: Deriving from `SECRET_KEY` (F8); one instance-wide key (one leak exposes everyone).

### R4. Platform recovery

**Decision**: Each workspace key is also encrypted to an instance RSA-3072 public key (OAEP-SHA256). Running services hold only `VAULT_RECOVERY_PUBLIC_KEY`. The private `VAULT_RECOVERY_KEY` is supplied only to an operator command, `vault_recover`, in a separate environment. If a normal service finds the private key in its environment, Vault refuses to start new work. A recovery request names one archive, needs a reason, and must be approved by a second instance admin. The result is a re-wrapped archive that the **workspace's admins** download normally; support staff receive no plaintext.

Turning recovery off creates a new workspace key version without a recovery copy, so it applies to future archives.

**Rationale**: Meets FR-055 to FR-057. The recovery copy is a database field, so permanent workspace deletion removes it. RSA-OAEP also works with an asymmetric KMS key held by a separate role.

**Alternatives considered**: A symmetric recovery key in the service (rejected by the spec); a recovery slot inside each archive (copies in customer storage could never be erased).

### R5. Transfer secret

**Decision**: The server generates a 256-bit random secret and shows it once. A key derived with HKDF wraps the DEK. For schedules, the derived base key is stored encrypted by the key provider, because later runs need it. For manual exports it is erased when the job ends.

**Rationale**: High-entropy secrets do not need a slow password hash. Neither instance's own keys are involved.

**Alternatives considered**: User-chosen passphrases (guessable offline); storing only a public key (anyone who learned it could forge archives, contrary to FR-032).

### R6. Consistent export without deleted data

**Decision**: One registry lists every exported model, each field, and each parent link. Reads use `_base_manager` inside a `REPEATABLE READ` transaction. A record is live only if it and every parent reached through a `CASCADE` link are live. Self-referencing trees (work items, pages, comments, labels) use a recursive query to find live rows under deleted ancestors. `SET_NULL` links to deleted rows are exported as empty. Files must also be uploaded and not marked `is_deleted`.

A test fails if any model or field in `plane.db` is neither exported nor explicitly excluded.

**Rationale**: Matches how the application itself propagates deletion (F4), closes the window before the background task runs, and guarantees that references resolve (edge case "Edits during export"). The test stops new models or secrets from slipping in or being missed.

**Alternatives considered**: Per-model serializers and managers (F3, inconsistent rules); `pg_dump` style copies (would include secrets).

### R7. Export job execution

**Decision**: One task streams the archive directly into a multipart upload, in order: records, attachments, manifest. Each part is sent with a checksum. The upload is completed only after all parts are acknowledged, then its size is checked before the job is marked complete. An unfinished multipart upload is never visible as an object.

**Rationale**: Meets FR-008 without a chord (F1) and without local disk for the whole archive. Row streaming plus four parallel part uploads should fit SC-001; [quickstart.md](./quickstart.md) includes the measurement that must confirm it.

**Alternatives considered**: Fan-out with a new result backend (more moving parts, harder snapshot consistency); building on local disk (up to 50 GB per worker).

### R8. One export at a time, and crash recovery

**Decision**: A partial unique constraint allows one queued or running manual export per workspace, and a separate one covers scheduled exports. A worker claims a job with a conditional update that sets a random `run_token`. All later updates require that token. A heartbeat thread writes every 30 seconds; a beat task running every 5 minutes fails running jobs that have been silent for 10. Jobs still queued after 10 minutes are sent to the queue again, which is safe because only one worker can claim them. Each run writes to its own storage key.

**Rationale**: The database enforces FR-007 under simultaneous requests. The token stops a late worker from overwriting a newer job. Recovery takes at most about 15 minutes, within the 30 allowed.

**Alternatives considered**: Redis lock (expires during long jobs, lost on restart); check then set (rejected by the spec).

### R9. Storage location and cleanup

**Decision**: A dedicated private bucket, `VAULT_S3_BUCKET_NAME`, separate from uploads (F6). Vault refuses to use the uploads bucket. Keys are random and contain no workspace details. Every key is recorded in a `VaultStoredObject` ledger **before** anything is written. The ledger has no foreign keys, so it survives workspace deletion (F5). An hourly sweep deletes expired and orphaned objects, all their versions, and unfinished uploads.

**Rationale**: Meets FR-012 and FR-057, including after crashes and workspace deletion.

**Alternatives considered**: A prefix in the uploads bucket (F6); bucket lifecycle rules alone (retention is per schedule, and they are not available everywhere).

### R10. Download

**Decision**: `GET .../download` checks current admin rights on the primary database, records an audit entry, and redirects to a presigned link valid for 10 minutes, with caching disabled. The link is never saved.

**Rationale**: Object storage supports ranged requests, so an interrupted transfer resumes against the same object after a new authorized request.

**Alternatives considered**: Proxying through the API (ties up web workers for large files).

### R11. Schedules

**Decision**: Vault keeps its own schedule table. A beat task runs every minute, claims due rows with `SKIP LOCKED`, creates the job and computes the next run in the workspace's timezone. Missed runs after downtime produce one backup, not a backlog.

**Rationale**: `django_celery_beat` rows are not workspace-scoped and would need syncing. The unique constraint in R8 also implements "skip if still running".

**Alternatives considered**: One `PeriodicTask` per schedule.

### R12. Destinations

**Decision**: S3, GCS and S3-compatible storage all use the S3 protocol; GCS is reached through its XML API with HMAC keys. `boto3` only **signs** requests, offline. Every request is sent through the repository's pinned client. HTTPS destinations receive a signed `PUT`. Deliveries never follow redirects.

**Rationale**: Letting `boto3` connect by itself would bypass the outbound guard. Signing all four multipart operations without network access works, including for GCS. *Verified by running.* No new dependency is needed. Credentials are always passed explicitly, and blank ones are rejected, because `boto3` would otherwise fall back to the platform's own credentials.

**Alternatives considered**: `google-cloud-storage` (new dependency with its own network stack); a custom `botocore` HTTP session (relies on internal APIs).

### R13. Outbound guard

**Decision**: Extend `plane/utils/url_security.py` with `require_https` and a body factory, and extend the blocked list (F10, F11). Vault calls it through one wrapper that applies HTTPS-only, size and 6-hour limits, and general error messages. Vault has its own `VAULT_ALLOWED_IPS` and `VAULT_ALLOWED_HOSTS`, ignored when `IS_SELF_MANAGED` is false. Addresses containing a username or password are rejected.

**Rationale**: Reuses reviewed code. Separate allowlists stop a webhook exception from silently widening Vault.

**Alternatives considered**: Validating the address and then connecting normally (open to DNS rebinding).

### R14. Import pipeline

**Decision**: Fetch into the Vault bucket → verify every segment → validate structure, instructions and records → pause for review → import. Nothing is parsed before the first full verification. The write phase verifies again, using an ETag condition so the object cannot change in between. Working files live in a private temporary directory, with an SQLite index of identifiers. Archive entries are read as streams and never extracted by name.

**Rationale**: Meets FR-032 and FR-033 with bounded memory. Python's ZIP reader used about 0.5 KB per entry, so the 1 million file limit needs about 0.5 GB. *Verified by running.* The entry count is checked before the directory is loaded.

**Alternatives considered**: PostgreSQL staging tables (heavy churn, needs its own cleanup).

### R15. All-or-nothing writes

**Decision**: All rows are written in **one database transaction**. Attachments are copied to new keys first and recorded in the ledger, so a failed import leaves only objects that the sweep removes. A clone is written under a temporary address and renamed as the last step.

**Rationale**: The transaction gives FR-045 directly: nothing is visible until commit, and failure needs no undo code. The late rename avoids blocking other people who try to create a workspace with the same address. The cost is a long transaction, which delays vacuuming; this is acceptable at one import per target.

**Alternatives considered**: Committing in batches with compensation (partial content visible, undo can fail).

### R16. Identifiers and references

**Decision**: Clone derives new IDs with UUIDv5 from a random per-job namespace, so no mapping table is needed. Migrate keeps IDs. Any ID already used outside the target, including by deleted rows, stops the import. A clash that appears later raises a constraint error, which rolls everything back with the same message. References resolve only to archive records or to records kept in the target. Embedded references in HTML, saved filters and view settings are rewritten or dropped and reported.

Work items get a new sequence number when theirs is taken in an existing project. Projects whose name or identifier is taken receive a suffix. Both are reported.

**Rationale**: Meets FR-040 to FR-043.

### R17. Writing without side effects

**Decision**: Records pass Vault validators that reuse `validate_html_content` and the models' own field validation, then go through `bulk_create`. Derived values that `save()` normally sets are computed explicitly: stripped text, comment descriptions, sequences. Timestamps are restored with `bulk_update`. `description_binary` and `description_json` are discarded and rebuilt from sanitized HTML (F15).

**Rationale**: Webhooks, activities and notifications are triggered by views, not by `bulk_create`, so FR-046 holds. Binary documents cannot be sanitized reliably.

### R18. People

**Decision**: An archive refers to people by a reference unique to that archive, not by account ID. Direct addition requires a proven source (R2), a current membership of the source workspace, and a match by verified email or by `Account` provider identity. Everyone else is invited. Content that needs an owner is assigned to a per-workspace import bot, with the original name kept in a nullable `imported_author_name` column. Pending references are stored and applied when that person accepts their invitation. Reactions, votes, assignments and subscriptions wait in the same way, as they cannot be given to a bot.

The importer becomes an admin of every project the import creates, so no project is left without one.

**Rationale**: Meets FR-048 to FR-053. The bot owns private pages, so nobody can see them until the owner joins. The nullable column avoids a join on busy endpoints and is a metadata-only migration.

**Alternatives considered**: Placeholder accounts per person (creates accounts without consent, reveals which emails exist).

### R19. Transform engine

**Decision**: A small interpreter over plain dictionaries with a fixed set of instructions, strict schemas and work limits. Templates use a purpose-written `{0}` substitution, never `str.format` or Django templates. See [contracts/transforms.md](./contracts/transforms.md).

**Rationale**: `str.format` allows attribute access. A closed set of operations meets FR-034 to FR-037.

**Alternatives considered**: Jinja sandbox, JSONLogic, CEL (broader than required, new dependencies).

### R20. Audit

**Decision**: A dedicated append-only table without foreign keys or `deleted_at`, written by the service layer. A database trigger rejects updates, and deletes within 365 days. Accepted actions write their entry in the same transaction as the change; if the entry cannot be written, the action fails. The client address honors `NUM_PROXIES`; the raw forwarding header is stored separately as unverified (F9).

**Rationale**: `APIActivityLog` covers API keys only and is kept for 14 days. Entries must outlive the workspace and the user.

### R21. Feature switch

**Decision**: `FEATURE_VAULT` is an instance configuration value, default `0`, read on the server for every request and task. While off, Vault endpoints return 404 and schedules do not run; cleanup continues.

### R22. Worker queue

**Decision**: Vault tasks go to a `vault` queue. The standard worker consumes both queues by default through a new `CELERY_QUEUES` variable, so existing deployments keep working. Large operators can run a dedicated Vault worker.

**Rationale**: Long exports could otherwise occupy every worker process and delay email and webhooks.

### R23. What an archive contains

**Decision**: Included and excluded models are listed in [data-model.md](./data-model.md#archive-contents). Work item activity and version histories are **excluded**, as are personal preferences and public publishing links.

**Rationale**: FR-003 does not list histories, and they can contain the text of deleted comments and descriptions, which would break the deletion guarantee. Importing a publishing link could make content public. The manifest and import report list these exclusions.

### R24. API surface

**Decision**: Endpoints live under `/api/workspaces/<slug>/` with session authentication. There is no `/api/v1` version in this release (F16). Agreed names work with or without a trailing slash, because the repository uses trailing slashes and Django cannot redirect a `POST`.

### R25. Limits set by planning

| Limit | Default |
|---|---|
| Compression ratio, per entry over 10 MiB | 200:1 |
| Record line length | 32 MiB |
| Manifest size | 16 MiB |
| Custom helpers / instructions per helper / instructions in total | 20 / 50 / 200 |
| Operations per record / template output | 1,000 / 64 KiB |
| Lookup or remap table entries | 10,000 |
| Invitations per import | 1,000 |
| Schedules / destinations per workspace | 10 / 10 |
| Review window before an import is cancelled | 24 hours |

All limits from the spec (50 GB, 200 GB, 10 million records, 1 million files, 6 hours) are operator settings.

## C. Open points for the PRD's owners

None block implementation; each has a default above.

1. The ten PRD changes listed in the spec.
2. Excluding histories (R23).
3. No API-key access in this release (R24).
4. GCS destinations need HMAC keys, not service-account files (R12).
