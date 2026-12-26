# Research: Workspace Export, Backup & Migration ("Vault")

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-26

Decisions were made from the repository as it stands, without stakeholder input. Paths are relative to the repository root; `api/` abbreviates `apps/api/plane/`.

## A. What the repository already provides, and where it falls short

| Existing piece | Finding | Consequence |
|---|---|---|
| `api/utils/url_security.py` (`pinned_fetch`, `pinned_fetch_following_redirects`) | Resolves once, validates, connects to the validated IP, no proxies, no automatic redirects | Reuse for **all** Vault outbound traffic. Three gaps, see D9 |
| `api/bgtasks/export_task.py` | Seven-day presigned URL saved on the row; raw exception text shown to users; `Issue.objects` with membership filter | Not a model for Vault; left unchanged (FR-068) |
| `api/settings/storage.py` `S3Storage` | Presigns with configurable expiry; MinIO links use the request host | Reuse for links, with `expiration=600` |
| `api/db/management/commands/update_bucket.py` | Applies a policy making **every existing object** publicly readable, and briefly the whole bucket while probing | Would expose archives. Must exclude the Vault prefix (D5) |
| `api/license/utils/encryption.py` | Static salt, derived from `SECRET_KEY`, returns `""` on any error | Unsuitable for Vault keys and credentials (D2) |
| `api/middleware/logger.py` `APITokenLogMiddleware` | Stores query, request body and **response body** of token requests | Would persist download links and transfer keys. Needs per-view redaction (D13) |
| `api/bgtasks/deletion_task.py` | Soft delete cascades asynchronously, row by row; `hard_delete` removes rows after `HARD_DELETE_AFTER_DAYS` (60) and never removes stored files | Export must check parents itself (D6); purge cannot rely on this path (D12) |
| `IssueManager`, `StateManager` | Hide archived, draft and triage records | Export and import use `all_objects` with explicit filters |
| `Issue.save()`, `IssueView.save()`, `IssueComment.save()` | Assign sequence numbers, sort order, completion dates; no `post_save` receivers except on `User`. Webhooks and notifications are dispatched from views | Bulk writes preserve values and trigger nothing (FR-051) |
| `IssueView.query`, `AnalyticView.query` | Stored JSON applied as ORM filter arguments | Never accepted from an archive; recomputed (D8) |
| Invitation acceptance (`api/app/views/workspace/invite.py`, `api/authentication/utils/workspace_project_join.py`) | Three acceptance paths. One matches the account email only, without proof of ownership, and the invite list returns the acceptance token | Not sufficient for FR-054 (D10) |
| `docker-entrypoint-worker.sh` | One worker on the default queue | Long jobs would starve notifications (D4) |
| `apps/proxy/Caddyfile.ce` | Request bodies, including those to MinIO, limited to `FILE_SIZE_LIMIT` (5 MB default) | Large uploads must be split (D7) |
| Notification list API and card | Only `entity_name="issue"`; the card renders nothing without an issue | Must be extended for FR-026 |

## B. Decisions

### D1. Archive container

- **Decision**: A small custom envelope around a plain USTAR tar: authenticated header, 1 MiB AES-256-GCM chunks with counter nonces and a last-chunk flag, then key slots and an Ed25519 signature. Records are gzip-compressed JSONL shards; attachments are stored as they are. Details in [contracts/archive-format.md](./contracts/archive-format.md).
- **Rationale**: Streams in constant memory for 50 GB, needs only `cryptography` (already a dependency), detects truncation, reordering and edits. The signature covers header, ciphertext and slots and is checked over the entire file before anything is decrypted (FR-036). It matters because a transfer-key holder can decrypt and so could re-encrypt; they cannot re-sign.
- **Reading tar safely**: Parse one 512-byte header at a time with `tarfile.TarInfo.frombuf` and accept regular files with whitelisted names only. `tarfile.open` would interpret extension headers, whose size an attacker controls, before we could reject them.
- **Alternatives**: ZIP with a manifest hash (hash can be recomputed); Fernet (whole file in memory); `age` or libsodium (new dependencies).

### D2. Key hierarchy

- **Decision**:
  - *Archive key*: random 256-bit, one per archive.
  - *Workspace key*: random 256-bit, versioned, wraps archive keys. Stored wrapped by the instance key provider.
  - *Key provider*: `VaultKeyProvider` with two implementations: `local` (`VAULT_MASTER_KEY`, plus `VAULT_MASTER_KEY_PREVIOUS` for rotation) and `aws_kms` (`VAULT_KMS_KEY_ID`, through the existing `boto3`). Errors raise; nothing falls back to `SECRET_KEY`.
  - *Transfer key*: an X25519 private key shown once. Only the public key is stored, which is enough to seal **future** scheduled archives to it and makes the secret unrecoverable from the product (FR-035).
  - *Instance signing key*: Ed25519. Its public half is embedded in every transfer key, so a receiving instance knows whose signature to require without any shared setup.
- **Rationale**: Leaking one archive key exposes one archive; destroying the workspace key makes leftover copies of the workspace slot useless.
- **Rotation**: New workspace key versions seal new archives; retired versions are kept for decryption until the workspace is deleted. Rotating the signing key requires reissuing schedule transfer keys; admins are told. FR-038 requires neither more nor less.
- **Alternatives**: Handing out the archive key itself as the transfer key (recoverable from the product, and impossible for future archives).

### D3. Emergency recovery

- **Decision**: Split each archive key into two XOR shares. Seal share A to every public key in custodian group A and share B to every key in group B. The service is configured with public keys only (`VAULT_RECOVERY_PUBLIC_KEYS_A`, `_B`). Private keys stay offline with the custodians.
- **Procedure**: An instance admin opens a request for one workspace; a current workspace admin confirms it in the product and receives a new transfer key; two *different* instance admins approve; each custodian runs an offline command that re-seals their share to that transfer key; the service adds the result to the archive. The service never sees a private key or the whole archive key. Every step is audited and all workspace admins are notified.
- **If the workspace has no reachable admin**: the request cannot proceed through the product. This is deliberate, because FR-037 requires a verified customer request.
- **Rationale**: Dual control is cryptographic, not only a policy check. On self-managed instances the operator generates both groups, so the vendor holds nothing (FR-038).
- **Enablement**: Vault cannot be switched on until a key provider and both recovery groups are configured.
- **Alternatives**: A single recovery key in the environment (PRD; rejected by spec decision 7); Shamir n-of-m (extra cryptographic code for no required benefit).

### D4. Job execution, single-export limit and crash recovery

- **Decision**: Celery tasks on a dedicated `vault` queue with its own worker. State lives in Postgres:
  - One manual export per workspace is a **partial unique constraint** on active rows. A losing concurrent insert returns the existing job.
  - Workers claim a job by compare-and-set with a random `attempt_token`; every later state change requires that token. A worker that was presumed dead therefore cannot complete, or release, someone else's job.
  - `last_progress_at` advances only when real work advanced. A reaper, every 5 minutes, fails jobs with no progress for 45 minutes.
- **Rationale**: No lock to leak; satisfies FR-014 and FR-015 with one mechanism. Tasks receive job ids only, never keys, credentials or addresses, because broker messages are persisted.
- **Queued jobs**: re-dispatched after 10 minutes (claiming makes duplicates harmless) and failed after 45, with a reason that says no worker is available.
- **Alternatives**: Redis lock (PRD; expires during long jobs or blocks after crashes); Celery `acks_late` (exceeds RabbitMQ's default 30-minute consumer timeout).

### D5. Storage of archives

- **Decision**: Private objects at `vault/{workspace_id}/{random}` in the existing bucket, or in `VAULT_S3_BUCKET_NAME` if set. No `FileAsset` row is created, so no asset route can reach them. Every object is recorded in a ledger **before** it is written. `update_bucket` skips `vault/`, and the `vault_check` command verifies that an anonymous read of a probe object fails.
- **Rationale**: FR-020, and cleanup after crashes. The ledger has no foreign key, so it survives removal of the workspace row.
- **Verification**: After upload, the object is read back in full and its signature verified before the job becomes `completed` (FR-016).

### D6. Consistent, complete, deletion-aware export

- **Decision**: Read all records in one `REPEATABLE READ READ ONLY` transaction on the primary, streaming with `.iterator()`. Progress is written from a helper thread, which has its own connection. Attachments are streamed after the transaction closes, from the list captured inside it.
- **Entity registry**: `api/vault/registry.py` declares for each model: exported fields (allowlist), references, containment parents, rich-text fields, natural keys and adjustable fields. Export, import, preview and tests all use it.
- **Deleted data**: Each query uses `all_objects`, requires `deleted_at IS NULL` on the record and every containment parent, and follows `parent` chains of work items, comments and pages to the root, because the asynchronous cascade may not have finished. For `FileAsset`, `is_deleted` and `is_uploaded` are checked as well.
- **Completeness guard**: A test enumerates every model in the `db` app and every field, and fails unless each is exported or listed as excluded with a reason. A future model cannot be silently omitted or leaked.
- **Excluded**, with reasons in [data-model.md](./data-model.md#excluded-models): credentials and integrations, logs, publish boards, personal state.
- **Rich text**: Only HTML is exported. Existing code (`copy_s3_object.py`, page duplication) already treats it as sufficient, and `apps/live/src/extensions/database.ts` rebuilds the binary form when it is empty. This also keeps opaque, unsanitizable binary out of imports.
- **Alternative**: Read replica (long queries can be cancelled, and it may lag).

### D7. Uploading and fetching archives for import

- **Decision (upload)**: The browser uploads numbered part objects using the existing presigned-POST method with a per-part size limit. Part size is `min(64 MiB, FILE_SIZE_LIMIT − 64 KiB)` when MinIO is behind the bundled proxy, otherwise 64 MiB. On completion the server records each part's size and ETag and reads parts in sequence with `If-Match`.
- **Rationale**: One POST is limited to 5 GB by S3 and to `FILE_SIZE_LIMIT` by the proxy. Presigned POST needs no change to the customer's bucket CORS rules, unlike multipart `PUT`.
- **Decision (address)**: The worker streams through the pinned client into Vault storage, HTTPS at every hop, at most 5 redirects, with size and total-time limits. From there the path is the same as for an upload.
- **Substitution between passes**: The archive digest from validation is stored and recomputed while writing; a mismatch rolls back.

### D8. Import pipeline

- **Decision**: `uploading` (uploads only) `→ queued → validating → awaiting_confirmation → confirmed → writing → completed`, ending otherwise in `failed`, `cancelled` or `expired`.
  1. *Validate*: verify signature over the whole file; check container and format version; decrypt; check structure and limits; validate and apply adjustments; validate and sanitize records; build the preview. Nothing is written to workspace tables.
  2. *Confirm*: the admin supplies conflict policy, restore opt-in and the people to invite. Confirmation expires after 24 hours.
  3. *Write*: attachments are copied to new keys, recorded in the ledger; then **one database transaction** writes all records and commits; then invitations are sent.
- **Rationale for one transaction**: It gives "complete or no trace" (FR-049) for both modes without compensating logic. On failure the ledger removes copied files.
- **Clone slug**: The workspace is inserted under a temporary slug and renamed as the last statement. Otherwise anyone creating a workspace with that slug would block for the length of the import.
- **Re-authorization**: The caller's rights are checked at submission, confirmation, before each entity group and before commit. If the archive was opened through source-admin rights, those are checked too.
- **Plan drift**: Conflicts are recomputed when writing. If anything not shown in the preview would be replaced or restored, the job returns to `awaiting_confirmation` with a new summary.
- **Identifiers**: Clone uses `uuid5(random per-job namespace, old id)`, so references can be rewritten without a mapping table. Rewriting covers foreign keys, identifiers inside filter JSON, mentions and embedded images. Unresolved references are cleared and reported.
- **Identifier ownership (Migrate)**: Every id is looked up with `all_objects`, across all workspaces. Any hit outside the target refuses the whole import with one fixed message. Updates also filter on the target workspace, and a race ends in a primary-key error and rollback.
- **Since-deleted items (FR-046)**: A record counts as deleted from the target if a soft-deleted row exists; **or** the archive came from this same workspace and the row is gone (permanent deletion removes rows after 60 days, while archives live up to 365); **or** a previous import ledger entry shows it was imported here and it is now gone.
- **Natural-key clashes** (same project identifier or label name, different id): the imported record gets a suffix, and the preview lists it. Work-item number clashes get the next number.
- **Timestamps**: Django's `bulk_create` overwrites `auto_now_add` and `auto_now` fields, so original dates are restored with `bulk_update` in the same transaction.
- **Sanitization**: `validate_html_content` for rich text, `sanitize_filename` for names, model field validation, `FILE_SIZE_LIMIT` and `ATTACHMENT_MIME_TYPES` for attachments. View and analytics queries are recomputed with `issue_filters`.
- **Alternatives**: Batched commits plus an undo log (partial state visible; undo of replacements is error-prone).

### D9. Outbound connections

- **Decision**: One module, `api/vault/outbound.py`, wraps `pinned_fetch` and is the only place Vault opens user-supplied addresses. Changes to the shared guard:
  1. *Streaming bodies*: the client tries each resolved address in turn, which would resend a half-consumed stream. Add a body factory called for each attempt.
  2. *Scheme policy*: add `require_https`, applied to every hop.
  3. *Blocked ranges*: additionally refuse any address that is not globally routable, and Azure's metadata address `168.63.129.16`, which is a public IP.
- **S3-type destinations**: `boto3` performs its own DNS lookup and would bypass pinning. It is used **only offline to sign** URLs, with explicit customer credentials, never the default credential chain, and the pinned client sends the request. Regions and bucket names are pattern-checked. XML responses are size-capped and parsed without entity resolution.
- **Google Cloud Storage**: through its S3-compatible XML API with HMAC keys, avoiding a new dependency.
- **HTTPS endpoint**: a single streamed `PUT` with an authorization header and a signature header.
- **Errors**: Every refusal or network failure maps to a short list of codes. Unresolvable and prohibited addresses share one code, so responses cannot be used to probe a network.
- **Approved internal addresses**: `VAULT_ALLOWED_INTERNAL_HOSTS` and `VAULT_ALLOWED_INTERNAL_IPS`, separate from the webhook lists so existing approvals are not widened. Plain HTTP is allowed only for these. Ignored, with an error log, when `IS_SELF_MANAGED` is false.

### D10. People, roles and authorship

- **Decision**: An import creates no memberships except the caller's own in a Clone.
  - **Authorship**: Each archived person not matched to a target member becomes a *placeholder* `User`: `is_bot=True`, new `BotTypeEnum.VAULT_IMPORTED`, inactive, no email, no usable password, not a workspace member. Required foreign keys such as `Page.owned_by` and names in the interface then work unchanged, and private pages are visible to nobody.
  - **Matching** to an existing target member: by user id if this instance signed the archive; otherwise by verified email, or by external sign-in reference where provider and issuer match. Only target *members* are considered, so nothing is revealed about other accounts.
  - **Invitations** use `WorkspaceMemberInvite` with a new `requires_verified_email` flag. For flagged invitations no API returns the token, and acceptance requires either the emailed token or `is_email_verified`. The flag is enforced on all three acceptance paths and in the external API serializer.
  - **Existing members** who could not be matched can be sent the same message to claim their content. Accepting never changes their role.
  - **On joining**, placeholder references in that workspace are moved to the real account. Project memberships from the archive are created then, not before, capped at the accepted workspace role.
- **Rationale**: Keeping the token out of the admin's view matters: otherwise the importing admin could register the address, accept, and read that person's private pages.
- **Projects in a Clone**: The caller becomes admin of public projects and of those where the archive already lists them as admin. Other secret projects follow the product's existing rules for workspace admins.
- **Alternatives**: Nullable authors plus a side table (requires changes to many models and screens).

### D11. Schedules and deliveries

- **Decision**: Own tables and a dispatcher that runs every minute with `SELECT … FOR UPDATE SKIP LOCKED`. The next run is always computed from *now* in the schedule's time zone, so an outage produces one catch-up run. Overlap is prevented by a partial unique constraint and recorded as `skipped`. Non-existent local times move forward; repeated ones run once.
- **Deliveries**: Rows with `next_attempt_at`; retries after 1, 5, 15, 60 and 180 minutes. Each attempt is recorded. A destination whose confirming admin is no longer an admin is paused when checked, immediately before sending.
- **Alternatives**: `django_celery_beat` rows per schedule (no overlap or catch-up control, customer data in a shared table).

### D12. Expiry and deletion

- **Decision**: An hourly sweep deletes expired archives, objects of failed jobs, abandoned uploads and incomplete multipart uploads. It also purges any workspace that is soft-deleted or missing. Deleting a workspace in the product enqueues the purge at once. A row is marked deleted only after storage confirms.
- **When a workspace counts as permanently deleted**: at the user's delete action, not 60 days later, because the product offers no way to undo it.
- These tasks run even when Vault is switched off (FR-007).
- Vault models do not use the soft-delete base class, so the asynchronous cascade cannot hide rows that still point at stored files.

### D13. Access checks, audit and log redaction

- **Decision**: All Vault views inherit one base view. It checks, in order: authentication, current admin role, release switch. It records refusals, since the `allow_permission` decorator does not, and gives the same answer for an unknown workspace and one the caller does not belong to.
- **Audit**: Append-only `VaultAuditEvent` with no foreign keys, so it outlives users and workspaces. For download links and transfer keys the record is committed **before** the response is returned; if it cannot be written, nothing is issued. Client address uses the framework's `NUM_PROXIES` handling rather than the first forwarded value, which callers can forge. Kept 400 days by default, never less than 365.
- **Unauthenticated refusals** are recorded when the workspace exists, at most 30 per address per minute; further ones are combined into one record with a count.
- **Redaction**: `APITokenLogMiddleware` gains a `process_view` hook. For views marked `redact_request_log` it stores no query, request body or response body.

### D14. Release switch

- **Decision**: Instance configuration `IS_VAULT_ENABLED`, default `"0"`, following `DISABLE_WORKSPACE_CREATION`, with a control on the same admin page and `is_vault_enabled` in the instance response.
- **Limitation**: The switch is per instance. Gradual rollout by workspace on Cloud would need a further mechanism and is not planned here.

### D15. API surface

- **Decision**: The full surface is in the session API (`api/app`). The token API (`api/api`, `/api/v1/`) offers exports only: start, list, status, download link. Imports, schedules, destinations and transfer keys need a signed-in session.
- **Rationale**: Automation needs exports. Operations that change trust or data should not be available to a leaked token. Both surfaces call the same services and base checks.

### D16. Interface

- **Decision**: A new admin-only settings page, *Vault*, with tabs for exports, backups, imports and history, plus "Create from archive" on the create-workspace page. The existing *Exports* page is untouched.
- **Testing**: `apps/web` has no unit-test runner; only `apps/live`, `editor`, `blocks` and `codemods` do. Adding one is out of scope. The interface is checked with types, lint, `react-doctor`, translation sync and the steps in [quickstart.md](./quickstart.md).

### D17. Adjustments

- **Decision**: A closed set of six operations validated by strict serializers and applied to plain dictionaries before record validation. Templates replace `{0}`, `{1}` with a regular expression; Python's `str.format` is never used, because it can read object attributes. Targets come from the registry's list of adjustable fields, which excludes everything FR-062 protects.

## C. Open points

No `NEEDS CLARIFICATION` items remain. For stakeholder review before release:

- Spec items marked **Confirm**: decisions 1, 5, 7 and inclusion of private content.
- D3: recovery is impossible without a reachable workspace admin.
- D12: purge at the delete action.
- D14: no per-workspace rollout on Cloud.
- SC-002 (20 minutes for 100,000 work items) is a target, not yet measured. Quickstart scenario 10 measures it.
