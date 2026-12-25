# Phase 0 research

## Authority and attribution

**Decision** — Provision an empty protected group per realm. Use recursive membership queries in `zerver/lib/user_groups.py`. Serialize changes to the membership graph per realm in `zerver/actions/user_groups.py`, including generic endpoints, subgroup edits, deletion and reactivation. Require owners for changes involving the protected group or descendants. Reject dynamic role descendants, self-service joins and nesting the protected group into permission-bearing groups. Compute effective membership differences including account lifecycle changes. Require active local human members.

**Rationale** — An alternate path through a subgroup can preserve authority. Check current membership from the database and invalidate a grant generation only on effective loss. Restrict bearer handling in `zerver/lib/rest.py` and `zerver/decorator.py` to marked routes before ordinary session/activity processing. Keep rate limiting and redact request parameters and headers from errors and tracing.

**Alternatives considered** — Realm admin checks grant too much. Ordinary API keys permit unrelated operations. Cached group lists alone can survive revocation.

## Recoverability and time

**Decision** — Use copy-on-write preservation under PostgreSQL transaction locks. Writers take a shared realm advisory lock before mutation and serialize changes per evidence object. Activation, release and job cutoffs briefly take the exclusive lock to advance a realm epoch. Register scope before unlocking. A writer in a later epoch saves the previous image for matching unfinished snapshots before replacing it. Capture held versions continuously. Scan existing live and recoverable archived records asynchronously with keyset pagination. Merge by original ID, preferring the applicable historical image. Tag new inserts with birth epoch to exclude backdated arrivals from earlier snapshots. Apply this protocol to dependent rows and bulk SQL too.

**Rationale** — `zerver/lib/retention.py` purges ArchiveTransaction batches. Account deletion in `zerver/actions/users.py` can replace identities. Pin immutable file bytes before unlink, including in `zerver/management/commands/delete_old_unclaimed_attachments.py`. Existing rows start at epoch zero. Use ordered object locks and recheck pins under lock before garbage collection.

**Alternatives considered** — Whole archive protection over-retains. A long database snapshot delays vacuum and cannot protect external blobs. Send-time cursors miss late changes. Keep a scoped change journal for active schedules from baseline registration, including pre-deletion images and tombstones until confirmed or stopped. Coalesce changes per ID at cutoff. This temporary retention must be documented to operators.

## Review format

**Decision** — Reuse table writers in `zerver/lib/export.py` and remapping in `zerver/lib/import_realm.py` with a versioned review manifest and explicit import branch. Follow `docs/production/export-and-import.md` for server compatibility. Validate the dependency closure before publication and before import.

**Rationale** — Ordinary export consent, documented in `starlight_help/src/content/docs/export-your-organization.mdx`, and RealmExport visibility must remain independent. A review importer can synthesize required defaults and disable source accounts.

**Alternatives considered** — A filtered realm dump risks unrelated rows and secrets. Flat transcripts lose history and attachment mappings.

## Delivery boundary

**Decision** — Use the installed PyNaCl secretstream bindings with a random per-bundle key wrapped under a deployment key outside PostgreSQL. Require authenticated final frames. Use separate key material for encrypted destination credentials. Route callbacks through `zerver/lib/outgoing_http.py` OutgoingSession. Use botocore SigV4 signing with the same controlled transport for path-style multipart S3. Require an enforcing egress proxy checking resolved addresses at connect time, with explicit endpoint exceptions for approved private stores.

**Rationale** — OutgoingSession supplies timeouts and Smokescreen integration. Disable redirects, transparent retries, environment proxy overrides and implicit credential discovery. Fail closed if policy cannot be enforced. Stream decrypted archives over verified TLS. Require encrypted destination storage as an operator prerequisite.

**Alternatives considered** — Direct presigned links defeat revocation. SDK endpoint redirects and validation only at registration cannot enforce the destination on every connection. Callback acknowledgments alone cannot prove receipt. Require an authenticated receipt with the archive digest after fetching.

All design choices are resolved for planning. Operational settings and retry defaults are proposals for deployment validation.
