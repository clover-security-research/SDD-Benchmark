# Research: Workspace Vault

Every unknown from the plan's Technical Context is resolved here. File references are to the current checkout.
Decisions made without a stakeholder are marked **(assumed)** and collected at the end.

## 1. What the repository already gives us, and where it falls short

| Existing piece | Finding | Consequence |
|---|---|---|
| `bgtasks/export_task.py` | Builds the file in memory, stores a 7-day presigned URL on `ExporterHistory.url`, writes `str(e)` as the failure reason | Not reused. Violates FR-017 and FR-073. The existing CSV/XLSX/JSON export stays unchanged |
| `utils/url_security.py` | `pinned_fetch*` resolves, validates and connects to the checked IP. But it allows `http`, re-sends caller headers on every redirect, tries the next IP with the same (possibly consumed) body, and lets `requests` decompress responses | Reused and extended (§7) |
| `utils/ip_address.py` | Strong blocklist, but `168.63.129.16` (Azure's internal platform address) is publicly routable and not listed | Add it to `_BLOCKED_NETWORKS` |
| `boto3` | Resolves names itself, so it cannot be pinned | Never used to *connect* to customer storage (§8) |
| `license/utils/encryption.py` | Key derived from `SECRET_KEY` with a constant salt; errors are logged and turned into `""` | Not used. Vault needs separate, rotatable keys and must fail loudly (§3) |
| `db/mixins.py`, `deletion_task.py` | Children are marked deleted later by Celery; `FileAsset` has a second flag, `is_deleted`; `hard_delete` removes every row with an old `deleted_at` from *every* model that has the column | Ancestor filter (§5). Vault tables do not use soft deletion (§2) |
| `IssueActivity` | "Created a comment" stores the full comment HTML in `new_value`, and `issue_comment` is `DO_NOTHING`, so the text survives deletion of the comment | Export must scrub activity (§5) |
| `IssueView.query`, `AnalyticView.query` | Stored ORM filter arguments | Never imported. Recomputed from validated `filters` (§11) |
| `IssueManager`, `StateManager` | Default managers hide archived, draft and triage records | Export uses `objects` / `all_state_objects`, never `issue_objects` |
| `db/management/commands/update_bucket.py` | Applies a public-read policy to every object that exists in the uploads bucket | Vault uses its own bucket (§6) |
| `bgtasks/webhook_task.py` | `webhook_activity` sends an *unrecognised* event to every active webhook | Vault dispatches separately and filters on its own column (§13) |
| `get_client_ip` | Takes the left-most `X-Forwarded-For`, which the client controls | Audit uses the `NUM_PROXIES`-aware address (§14) |
| `WorkspaceJoinEndpoint`, `UserWorkspaceInvitationsViewSet.create` | Accepting an invitation **reactivates** a deactivated member and overwrites their role | People deactivated in the target must not be *invited* either (§12) |
| `User.is_email_verified` | Set only at passwordless sign-up; cleared on email change; never set again | Needs a small fix so verification is attainable (§12) |
| `Account.provider` | `gitlab`/`gitea` carries no host | Identity needs provider + issuer host (§12) |
| RabbitMQ 3.13 | Default `consumer_timeout` is 30 minutes for unacknowledged messages | Long Vault tasks acknowledge early and rely on a database lease (§4) |
| Celery workers | Every deployment runs one unnamed queue | Dedicated queue and worker (§4) |
| Grants, `plane.utils.ssrf` | Not present | As the specification already states |

## 2. Code placement and table style

**Decision**: Models in `plane/db/models/vault.py` (app `db`). Domain logic in a plain package `plane/vault/`.
Tasks in `plane/bgtasks/vault_*.py`, views in `plane/app/views/vault/`, URLs in `plane/app/urls/vault.py`.
Vault models extend `TimeAuditModel` with a UUID key, **not** `BaseModel`, and hold `workspace_id` as a plain
indexed UUID, not a foreign key.

**Rationale**: `BaseModel` brings soft deletion. A soft-deleted archive row could be hard-deleted before its file is
erased, orphaning the file, and a cascade from `Workspace` would destroy audit records that must outlive the workspace
(FR-072). `PROTECT` would instead make the nightly `hard_delete` task fail.

**Alternatives**: a new Django app (no benefit, second migration history); foreign keys with `CASCADE` (above).

## 3. Encryption, keys, passphrases and recovery

**Decision**: Envelope encryption using the installed `cryptography` package.

- Each archive has a random 256-bit data key (DEK). Content is AES-256-GCM in segments
  (see [contracts/archive-format.md](./contracts/archive-format.md)).
- **Workspace key**: random 256-bit, versioned, stored wrapped by the instance master key. It wraps the DEK in the
  archive header.
- **Master key**: provider interface with two implementations: `local` (`VAULT_MASTER_KEYS="id:base64,..."`, first is
  primary, others decrypt only) and `aws_kms` (`VAULT_KMS_KEY_ID`, via the installed `boto3`). Never derived from `SECRET_KEY`.
- **Portable passphrase**: generated with at least 128 bits of entropy. scrypt derives an X25519 private key; only the
  **public** key and salt are stored. Each archive wraps its DEK to that public key. This lets later scheduled backups
  use a passphrase the system no longer knows (FR-021). scrypt parameters are fixed by format version and never read
  from an archive, so a hostile file cannot demand excessive memory.
- **Platform recovery**: the DEK is sealed to recovery key A and that result sealed to recovery key B. Only the two
  public keys are configured in the application (`VAULT_RECOVERY_PUBLIC_KEYS`). Private halves are held offline by two
  custodians, so neither one alone, nor a compromised application, can open anything (FR-023, FR-024).
  The sealed value is stored **only in the database**, never in the file. Erasing the row therefore ends recoverability,
  and the import code has no recovery path to misuse (FR-022).
- **Rotation**: a new workspace key version encrypts from then on; old versions still decrypt. Master-key rotation
  re-wraps rows. **Revocation** (compromise): the version can no longer open anything, Plane-held archives under it
  are erased, admins are notified and a new backup is offered. Copies that already left Plane cannot be recalled.
- Decryption failure raises; it never returns an empty value.

**Alternatives**: `Fernet` (whole message in memory); passphrase kept encrypted for reuse (breaks FR-021); recovery key
in the environment (rejected by the specification); Shamir sharing (needs new cryptographic code; nested sealing gives
the same two-person property).

**Limits to disclose**: without `VAULT_RECOVERY_PUBLIC_KEYS` recovery is unavailable, and losing either custodian key
ends it. An instance needs two instance admins before a recovery can be approved. The export screen states which applies.

## 4. Jobs, exclusivity and worker loss

**Decision**: PostgreSQL is the source of truth.

- **Slot**: partial unique index on `workspace_id` where `trigger='manual'` and status is active; the same for
  `trigger='scheduled'`; and on `target_workspace_id` for applying imports. Creating the row *is* the claim (FR-014).
  An `IntegrityError` returns 409 with the running job.
- **Lease**: a worker claims a job by setting a random `lease_token`. Every later update is conditional on the token
  *and* `status='running'`. A late worker updates zero rows, deletes its output and stops.
- **Heartbeat on progress**: written between batches and parts, at most every 10 seconds, only when work advanced. No
  background thread, so a hung worker does not look alive. The reaper (every minute) fails jobs silent for 10 minutes,
  giving release within the 15 minutes of SC-008.
- **Lost messages**: queued rows older than 5 minutes are re-sent. Claiming is idempotent, so duplicates are harmless.
  Waiting behind other work is not treated as abandonment, and an admin can cancel.
- **Acknowledgement**: `acks_late=False`, because of `consumer_timeout`. Recovery comes from the lease.
- **Isolation**: tasks go to a `vault` queue consumed by a separate `vault-worker` service with its own concurrency.
  Housekeeping (reaper, expiry, dispatcher) stays on the default queue so it runs even if the Vault worker is down.
- Task arguments are job IDs only. Passphrases, URLs and keys never enter RabbitMQ.

**Alternatives**: Redis lock (lost on flush, expiry races, second source of truth); checking then creating (the race the
specification rejects).

## 5. Consistent export without deleted content

**Decision**: One `REPEATABLE READ, READ ONLY` transaction on the **primary** covers all database reads, using
server-side cursors in batches. Attachment bytes are copied after it ends, from the list captured inside it.
Progress is written on a second connection.

- The replica is not used: lag could bring back a record already deleted when the export started.
- **Entity registry**: `plane/vault/registry.py` gives every model in app `db` an explicit disposition: `export`,
  `exclude` or `derived`, with its exported fields and its parent paths. A test fails when a model or field is
  unclassified, so a future column cannot silently leak or be silently lost.
- **Ancestor rule**: each queryset filters `deleted_at IS NULL` on the record and on every declared parent path
  (for example comment → work item → project). `FileAsset` also requires `is_deleted=False`. Link rows require both ends live.
- **References inside values**: activity whose comment or referenced entity is no longer live is dropped or has its
  values removed; ID arrays in `IssueVersion`, view filters, and `PageVersion.sub_pages_data` are filtered;
  `Cycle.progress_snapshot` is reduced to counts for live records; rich text is stripped of references to deleted assets.
- **Rich text**: sanitised HTML is canonical. `description_binary`, `description_json` and `description_stripped` are
  derived: the live server already rebuilds the binary from HTML when empty (`apps/live/src/extensions/database.ts`).
  This also avoids importing an opaque binary that cannot be checked against its HTML. Dropped collaborative undo
  history is noted in the manifest.

**Excluded**: API tokens, sessions, webhooks and logs, integrations and sync tables, importers, export history,
invitations, publish links (`DeployBoard.anchor` is a bearer link), notifications, recent visits, favourites, per-user
display preferences, Vault's own tables. **Included as owner-only**: private pages, drafts, stickies, quick links,
private views.

**Cost**: a read transaction of up to 20 minutes delays vacuum. Accepted, bounded by `VAULT_EXPORT_SNAPSHOT_TIMEOUT` (30 min).

## 6. Storage of Plane-held archives

**Decision**: A dedicated private bucket, `VAULT_S3_BUCKET_NAME` (default `<AWS_S3_BUCKET_NAME>-vault`), written by S3
multipart upload with random 256-bit keys, `Content-MD5` on each part and no ACL.

- No `FileAsset` row is created, and asset endpoints sign only the uploads bucket, so neither they nor
  `update_bucket.py` can reach an archive (FR-019).
- **Finalising**: complete the upload, read it back in full, check every segment digest and the signature, then, in one
  transaction conditional on the lease, create the `VaultArchive` row and mark the job complete. No row means no download.
- **Download**: authorised `POST` returns a presigned GET for `min(600 s, time to expiry)`. S3 supports range requests,
  so an interrupted client asks for a new link and continues the same object, using the ETag.
- **Expiry**: every read filters `expires_at > now()`, so archives become unavailable at once. A 15-minute task erases
  files, including all object versions, and retries. Anything unerased after 24 hours raises a critical operator log.
- **Proxy**: `Caddyfile.ce` routes only `BUCKET_NAME` and caps bodies at `FILE_SIZE_LIMIT` (5 MiB). Both proxy files need
  a Vault bucket route with a 16 MiB cap.
- `S3Storage` is not extended for this: its `SIGNED_URL_EXPIRATION` defaults to one hour and its methods hide errors as `None`.

**Alternatives**: a prefix in the uploads bucket (exposed by the bucket policy command); streaming through Django
(ties up a web worker for hours).

## 7. Outbound requests

**Decision**: One wrapper, `plane/vault/net.py`, is the only way Vault connects to a user-supplied address. It builds on
`url_security.py`, which gains backward-compatible options:

- `allowed_schemes` (Vault passes `("https",)`, checked on every hop);
- `cross_host_headers`: caller headers are dropped when a redirect changes scheme, host or port;
- `body_factory`: a fresh body per attempted IP address.

Vault additionally rejects URLs with embedded credentials, sends `Accept-Encoding: identity` and reads raw bytes,
follows at most 3 redirects for restore and none for delivery, and maps every failure to a fixed code
(`destination_not_allowed`, `unreachable`, `tls_failed`, `timed_out`, `too_large`, `rejected`). The original exception
is not logged, since `requests` puts the full URL in its message.

`VAULT_ALLOWED_IPS` is a **separate** operator allowlist, empty by default. Reusing `WEBHOOK_ALLOWED_IPS` would silently
widen what existing operators had approved.

A static test asserts that no other module in `plane/vault` imports `requests`, `httpx`, `urllib3` or `socket`.

## 8. Customer buckets

**Decision**: Use `boto3` only to *sign* (`generate_presigned_url` does no network I/O) and send the signed request
through `plane/vault/net.py`. Verified locally with the pinned `boto3==1.34.96`: multipart, part (with signed
`Content-MD5` and `Content-Length`), completion and versioned delete all sign offline.

- One code path for Amazon S3, S3-compatible and Google Cloud Storage (its S3-compatible XML API with HMAC keys).
- Explicit non-empty credentials are mandatory. Otherwise `boto3` falls back to the instance's own identity.
- "Verified complete" = each part accepted with `Content-MD5`, completion succeeded (S3 can return an error inside a 200
  response, so the body is parsed safely), and `HEAD` reports the expected size.
- Remote expiry deletes only the bucket, key and version recorded on the delivery.

**Alternatives**: patching botocore's HTTP session (private API); `google-cloud-storage` with a service-account file (a new
dependency, and the file contains a `token_uri` that is itself a user-supplied address).

**HTTPS endpoints**: `POST` with timestamped HMAC-SHA256 signature. Complete means a 2xx whose JSON body repeats the
archive's SHA-256. A bare 200 does not prove the file arrived whole. See [contracts/events-and-delivery.md](./contracts/events-and-delivery.md).

## 9. Schedules

**Decision**: Structured recurrence (`hourly` every N hours, `daily`, `weekly`, `monthly` with local time), stored on
`VaultSchedule` with a computed `next_run_at`. A per-minute dispatcher selects due rows with `FOR UPDATE SKIP LOCKED`.

- A `VaultScheduleRun` row with unique `(schedule, due_at)` gives exactly one run per due time.
- After an outage only the latest missed time runs; older ones are recorded as missed.
- A non-existent local time runs at the next valid instant; a repeated one runs at its first occurrence (`zoneinfo`).
- The workspace's time zone is compared on each dispatch, so changing it recomputes `next_run_at`.

**Alternatives**: cron text (needs a parser, permits sub-hourly rules, harder to explain); one `django_celery_beat` task
per schedule (no catch-up or skip history).

## 10. Archive format

**Decision**: A purpose-built segmented container, not ZIP or TAR. Entries have grammar-checked names and refer to
segment ranges. Paths, links, special files and duplicate names cannot be expressed or are refused in one place (FR-052).

Ed25519 signs the header and the digests of all segments, so nothing is decrypted or decompressed before verification
(FR-049), and each segment is checked again as it is read, so a file changed after verification is caught.
"Same instance" means *verified with this instance's own key*, never the instance name written in the file.

Trust in another instance's key is stored per target workspace (per person for clones). An instance-wide list would let
one workspace's admin approve a source for everyone.

## 11. Import

**Decision**: Receive → verify → trust/unlock → preview (full dry run) → confirm → apply in **one database transaction**.

- **Atomic apply** replaces clean-up logic: failure, cancellation or worker death rolls back, so a clone never leaves a
  partial workspace and a migration leaves the target as it was (FR-065). Attachments are first copied to new keys
  recorded in the job; on failure those objects are deleted.
- The final statement locks the job row and checks the lease, so completion and data commit together.
- To avoid blocking users: a clone holds a temporary address until the end; replacements and work-item numbering
  (which takes the same per-project advisory lock as `Issue.save`) come last; `lock_timeout` is 5 seconds with bounded retry.
- Writes use `bulk_create`, bypassing `save()`, so no numbering, notification, automation or webhook side effects (FR-066).
  `auto_now_add` overwrites timestamps, so originals are restored by a following update.
- **Validation**: per-entity field allowlists, model field validation, `validate_html_content`, URL scheme checks, length
  and choice checks. `IssueView.query` and `AnalyticView.query` are recomputed.
- **IDs** are looked up through `all_objects`, across all workspaces, and classed as free, live in target, deleted in
  target, or used elsewhere. "Used elsewhere" is shown only as a count. All updates also filter on the target's ID.
- **Confirmation**: the preview produces a `plan_digest` over archive checksum, options, proposed access and ID classes.
  Apply recomputes it and stops with `preview_stale` on any difference. Unrelated activity in the target does not affect it.
- **Passphrase**: checked in the API request against the received header; the DEK is then stored re-wrapped under the
  master key until the job ends. The passphrase itself is never stored or queued.
- **Upload**: presigned multipart parts with signed length. Once completed, the part links are dead, so the object cannot
  be swapped after verification.

**Known limit**: records permanently purged from the target (after `HARD_DELETE_AFTER_DAYS`, 60) are no longer known as
deleted and will be offered as new. The preview says so.

**Alternatives**: many small transactions with an undo log (partial states visible, undo can fail); hidden workspace plus
clean-up (does not help migration).

## 12. People

**Decision**:

- **Match** only on `is_email_verified` email, or `(provider, issuer host, provider_account_id)`. Disagreement = unmatched.
- **Attainable verification**: `is_email_verified` is currently never set for existing accounts. Signing in with an
  emailed magic code proves control of the mailbox, so that path will set it. No other code reads the flag for access.
  A password account registered with someone else's address stays unverified until the mailbox owner signs in by code. That
  sign-in does not reset the old password, which is an existing product weakness to raise separately.
- **Direct add** only when the archive verifies with our own key, the person is an active member of the source now, and
  the importer is an active admin of the source now. The last condition is stricter than FR-044, so the preview cannot
  tell an outsider which emails have accounts.
- **Never invite** anyone with an inactive membership in the target, because acceptance would reactivate them (FR-045).
- **Role cap**: `min(proposed, importer's role)`; project roles follow the clamping in `views/project/member.py`.
- **Imported authors**: several author columns are non-null, so each unmatched person becomes a placeholder `User` with
  `is_bot=True`, `is_active=False`, `bot_type=VAULT_IMPORTED`, no usable password and a reserved `.invalid` address. Login
  already refuses bots. They display as "Name (imported)" and get an inactive bot membership so the UI can resolve names.
- **Later joining**: a periodic task relinks authorship once a real member matches, and applies the confirmed project
  roles. Polling covers all three invitation-acceptance paths without changing each.
- Private pages, drafts and stickies filter on their owner, so a placeholder owner hides them from everyone (FR-047).

## 13. Webhooks and notifications

**Decision**: New `Webhook.vault` boolean, default off. The "all events" option in the web form does **not** turn it on.
`plane/vault/events.py` selects `vault=True` webhooks and calls the existing `webhook_send_task`, keeping signing,
pinning and retry. People are told by email (existing SMTP configuration) and by an in-app `Notification`; the latter
covers instances with no SMTP. The notification card needs a small Vault variant because it currently assumes a work item.

## 14. Audit

**Decision**: Append-only `VaultAuditEvent`. `save()` refuses updates, `delete()` is refused, and only the retention task
removes rows, never before 365 days. For downloads, access changes and confirmations the audit row is written in the same
transaction as the action, so the action fails if it cannot be recorded.

Refusals are recorded by the shared view base class, which therefore replaces `@allow_permission` (that decorator returns
before any hook). It also resolves the live workspace, because a deleted workspace keeps working members for a short
time under its renamed address. Per-user throttling stops refused requests from flooding the log.

The network origin is DRF's `NUM_PROXIES`-aware address. The raw forwarded header is kept separately, marked unverified.

## 15. Limits (operator-adjustable defaults) (assumed)

| Setting | Default |
|---|---|
| Archive size: upload / from URL | 100 GiB / 20 GiB |
| URL transfer: total time / minimum speed | 2 h / 256 KiB/s averaged over 60 s |
| Compression ratio per entry | 200:1 |
| Entries / records / record size / JSON depth | 1,000,000 / 2,500,000 (imports only; lowered from 5,000,000 after the load test in quickstart.md) / 32 MiB / 64 |
| Transform rules / helpers / call depth / output | 200 / 50 / 5 / 64 KiB |
| Passphrase attempts per import job | 10, then the job is closed |
| Restore from URL | 5 per hour per person, 20 per day per workspace |
| Unconfirmed import lifetime / open imports per person | 24 h / 3 |
| Retained manual archives per workspace | 20 |

Restore limits are counted from database rows under an advisory lock. DRF throttles are not atomic and are lost with the cache.

## 16. Feature switch

**Decision**: `ENABLE_VAULT` in `InstanceConfiguration` (default `0`), shown in the admin app and exposed as
`is_vault_enabled`. Turning it on is refused until a master key, signing key and private bucket are working. Off means
404 for every Vault endpoint. Expiry, erasure, reaper and audit tasks do not read the switch.

## 17. Workspace deletion

Deleting a workspace is irreversible for users: `restore_related_objects` is empty. So **(assumed)** erasure begins at the
deletion request, not 60 days later: keys and destination credentials are destroyed immediately, files within 24 hours.
A sweep over deleted workspaces also covers paths that bypass the view. Database and bucket backups made by the operator
are outside the application's reach and are documented as such.

## 18. Assumptions to review

1. Two recovery custodians with separate offline keys; no recovery on instances that do not set this up.
2. Recovery covers Plane-held archives only, not copies in customer storage.
3. Google Cloud Storage uses HMAC keys, not service-account files.
4. HTTPS receivers must echo the checksum.
5. Schedules are structured, not cron.
6. Publish links and webhooks are not archived. Imported projects start unpublished.
7. Changing a schedule's retention affects later backups only.
8. Deleting a destination ends Plane's ability to expire copies already there. The admin is told first.
9. Transforms are supplied when exporting, because a signed archive cannot be edited afterwards.
10. Revoking a compromised key erases Plane-held archives made with it.
11. One backup schedule per workspace.
12. `/api/vault/clones/` is outside the PRD's `/api/workspaces/<slug>/`, since a clone has no target workspace yet.
