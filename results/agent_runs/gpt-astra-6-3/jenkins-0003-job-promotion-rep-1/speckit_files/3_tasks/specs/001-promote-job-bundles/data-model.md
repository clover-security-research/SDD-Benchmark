# Promotion data model

Use opaque random IDs, stable Jenkins user IDs and UTC instants. Persist versioned records privately under JENKINS_HOME/promotions. Atomically replace metadata and guard transitions by expected revision. Never persist passphrases, plaintext slots or raw remote errors.

| Record | Fields and invariants |
|---|---|
| Settings | Positive byte limit, staging TTL and review lifetime, default 200,000,000 bytes, 24 hours and seven days. Admin writes only. Capture deadlines on creation. |
| Folder policy | Local folder ID, protection flag, revision, unique named links with canonical source URL, pinned key and verification time. Maintain mapping on rename, invalidate previews on move or deletion. Never inherit links implicitly. Protection covers descendants. |
| Trusted target | Public key, fingerprint, verified target URL, accepting admin and time, revocation time. Rotation requires fresh acceptance. |
| Bundle | SHA-256 of original bytes, [manifest and entries](contracts/bundle.md), one or more nonoverlapping roots. Each maps beneath one destination by local name. |
| Preview | ID, actor, destination, link and selection or upload digest, staging reference, created/expiry times, revision, stale reason, policy versions. Each row stores relative path, type, destination version or absence, action, masked diff, changed secret count and warnings. Hash exact destination configuration privately for drift checks. |
| Request | ID, revision, requester, submitted time, fixed deadline, state and transition log, preview revisions, retained upload or linked selection, approver, reviewed revision, applied snapshot, operation ID and safe failure reason. |
| History | Operation ID and item ID, importer, approver if any, origin/digest, sanitized manifest, reviewed and actual item diffs, action and commit time. Restrict readers to their item's projection, filtering unrelated paths. |
| Journal | Operation ID, affected paths, original XML and local metadata, planned creates, progress, commit marker and pending history/events. Restrict access as for controller secrets. |

## Transitions

- A preview has no item effects. Ordinary confirmation consumes its revision once. Protected submission persists open state and moves upload material into separately protected storage before staging cleanup. Wrap recovered upload keys with a Jenkins ConfidentialKey. Keep the immutable original archive.
- Open → open on requester-only linked refresh. Compare-and-set prevents concurrent approval of a superseded revision. Failure marks the last good preview stale. Membership drift at approval stays open and requires refresh and review. Destination drift invalidates confirmation. Resubmit uploads after a fresh preview.
- Open → expired at deadline, checked inline and by sweeper. Open → approved only after independent authorization, latest pull and exact path/type set equality. Record both snapshots even for same-list value changes. Approved → applying under exclusive claim → applied or failed. Denials leave open requests unchanged. Terminal states reject retries. Never restart a claimed operation as a new application.
- Release staged bytes after application or TTL, pending bytes after resolution, and recovery material only after durable resolution. Retain masked audit records independently.

## Journal and reporting

Before the first mutation flush the complete rollback plan and snapshots. Record intent before each parent-first write. On failure remove new items child first and restore every touched existing configuration including the failing one, reload objects and restore registrations. Recover unfinished journals before builds or writes resume at startup. Keep affected items unavailable if recovery fails and retry recovery with administrator diagnostics.

A durable commit marker makes staged history visible and determines recovery direction. Finalize state, indexes and queued notifications idempotently by operation/item ID. Deliver successful audit events after commit, allowing consumers to deduplicate retries. Listener errors cannot reverse a commit. Count completed exports, pulls, committed imports and create/update totals, request openings, approvals and expirations once by transition ID. Report median initial preview-to-commit duration across successful operations, separate from the end-to-end trial timer.
