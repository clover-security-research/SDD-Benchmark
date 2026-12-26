<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors -->
<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

# Research decisions

## Capture before home-storage mutation (FR-007–009)

**Decision.** Register a home-storage wrapper at filesystem setup while the app is enabled, including for accounts that have no active hold yet. Resolve the owner from the backing home mount, including writes through shares. Enclose the destructive operation in an owner-scoped guard and record every affected preimage before delegating. Cover writable streams (including truncate on open), stream writes, overwrite by copy/rename, cross-storage moves out of a home, chunk assembly and recursive folder removal. Identify paths lost on both ends of a move. Preserve the logical native bytes through the storage API, including object-backed homes. Check mount boundaries during directory walks. Ordinary renames that retain identity within the home only require capture of a replaced target.

**Rationale.** The wrapper surface in `lib/private/Files/Storage/Wrapper/Wrapper.php` has separate entry points for bulk writes and cross-storage operations. `apps/files_trashbin/lib/Listener/EventListener.php` registers its own wrapper at priority 1. Verify wrapper ordering with actual DAV PUT, MOVE and DELETE so capture precedes trash relocation and reads the same bytes as a normal authorized download. Exclude appdata, incoming share mounts and unrelated storage. Keep indicators entirely inside case-authorized views.

**Alternatives considered.** A post-delete listener loses the original. Depending on regular versions misses disabled versioning, purges and writes that versioning coalesces. A visible system tag could disclose silent holds.

## History and expiry (FR-008–009)

**Decision.** Add a synchronous pre-purge integration at the start of both single/nested item removal and empty-trash operations. Enumerate original paths, IDs, trashed versions and descendants while metadata and bytes still exist. Protect standalone version removal and recursive version cleanup before mapper rows are removed. Reuse an existing preservation record only when it identifies the same original state. Manual purge continues after capture. For automatic expiry, consult a shared optional policy at the actual destructive boundary, covering scheduled, quota-triggered and per-file expiry. Use original storage owner even for disabled users. Preserve bytes independently of the retention app via the guarded home mutation path.

**Rationale.** In `apps/files_trashbin/lib/Trashbin.php`, delete() removes associated versions before its existing before-delete event, while deleteAll() removes the whole trash root. In `apps/files_versions/lib/Storage.php` both expireOlderThanMaxForUser() and expire() remove history. The versions cleanup command can delete entire trees. Guarding only the nightly jobs leaves other callers unprotected. No retention app ships in this checkout. Verify the optional installation using its ordinary deletion workflow at integration time.

**Alternatives considered.** Disabling user purge changes Files behavior and reveals a silent hold. Retaining trash paths as evidence makes recoverability depend on a mutable namespace.

## Activation, overlapping holds and cleanup (FR-005, FR-008–009, FR-021)

**Decision.** Use the server lock provider across processes. Mutations acquire a shared owner lock before checking active assignments and keep it through stream close/commit. Activation, release and nightly purge acquire it exclusively, in stable UID order across multi-account transitions. Use existing file locks or equivalent path locks through capture and mutation, including subtree enumeration. Apply the same owner barrier to open writers before hold activation, so the activation response cannot precede completion of an unprotected earlier write. Evaluate assignments on the primary DB, never a delayed cache. A case close commits its status and releases together. Retain copies per account while any open assignment remains. Nightly cleanup reacquires the exclusive lock and checks for a new hold before deleting any bytes.

**Rationale.** Queue delays or a zero-count check followed by unlocked unlink can lose evidence after reactivation. To bridge DB and blob storage, stream each preimage to a private unique object, count bytes and hash while copying, verify completion, then commit immutable metadata before allowing destruction. Abort the mutation if capture fails. Associate records with operation IDs and distinguish captured preimages from confirmed deletions; reconcile interrupted operations before serving a deletion fallback. Retry orphan staging cleanup and incomplete post-release deletion idempotently. For a folder, finish the full preflight before the first destructive step.

**Alternatives considered.** A nightly held-user list introduces an activation gap. Separate copies per case multiply storage and complicate release. A database transaction alone cannot roll back a filesystem delete.

## Delegation, notice delivery and audit (FR-001–007, FR-021–023)

**Decision.** Use the delegated settings mechanism in `lib/public/Settings/IDelegatedSettings.php` for eligibility to open cases. Evaluate current team membership separately. Create durable per-channel sends with the hold transaction, dispatch immediately after commit and recover unfinished sends with cron. Serialize dispatch with assignment generation changes so a stale queued reminder cannot be sent after transition to silent. Log sends, failures and acknowledgement in the relevant case only. Use the Notifications and mail APIs, localizable UI text and a logged-in acknowledgement page. Append immutable case events and use the admin audit integration in `apps/admin_audit/`. Provide a persistent admin-only audit sink when the listener is unavailable.

**Rationale.** Delegation, membership and notice receipt grant three different sets of rights. Per-assignment generations support independent schedules across cases and prevent an old link acknowledging a replacement notice.

**Alternatives considered.** Group-wide case visibility would disclose unrelated matters. Sending email in the storage transaction would couple protection to mail delivery.

## Discovery and native resolution (FR-010–015)

**Decision.** Reuse the registry and contracts under `lib/unstable/Search/` with the bundled Files, CalDAV and CardDAV implementations. Page by stable order, offset and limit. Retain yielded matches when providers signal AccountUnavailableException or SearchTruncatedException and record the affected pair. Persist only permitted owned matches. At dereference time, resolve the tuple and confirm authoritative owner, home mount or DAV collection. Recheck under the same scope when opening the native. Review uses get() and readContent() and can fall back to a confirmed file deletion capture. Add provider-specific scope or failure reporting only where the existing provider lacks it.

**Rationale.** Providers already define selectable and detail-only fields, types and available filters. Persisting the tuple separately from result membership preserves links across search deletion.

**Alternatives considered.** A cross-user index would duplicate provider permissions and require a separate freshness model. A saved file path cannot distinguish replacement from rename.

## Archive, recipients and reporting (FR-015–020, FR-022–023)

**Decision.** Stage archives privately, reconcile per-reference outcomes, include a case-log sequence cutoff and verify final size/checksums before publication. Reuse the HTTP client for operations it can safely express. Put recipient validation and address pinning below the three platform adapters. The local-address override in `lib/private/Http/Client/DnsPinMiddleware.php` does not by itself provide the required pinning. Configure Relativity for the partner's actual ingestion resource and verify authenticated receipt in partner acceptance. Treat the configured WebDAV collection and S3 bucket/prefix as recipient boundaries. Compute opt-in metrics from case, assignment, coverage, preservation and delivery records; group search durations by provider and divide distinct incomplete run/custodian pairs by attempted pairs. Count completed deliveries by destination type, excluding retry attempts.

**Rationale.** Named destinations and asynchronous jobs cross both case and network permission boundaries. Binding every attempt to an actor, destination revision and authorized endpoint makes later revocation effective. Streaming hashes measure what counsel receives.

**Alternatives considered.** Public file shares would detach archive access from case revocation. Generic follow-redirect behavior and an unrestricted internal-network switch cannot enforce recipient-specific approval.
