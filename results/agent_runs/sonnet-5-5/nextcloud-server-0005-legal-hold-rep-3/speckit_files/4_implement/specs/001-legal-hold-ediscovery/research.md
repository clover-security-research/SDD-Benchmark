# Research: Legal Hold and eDiscovery

No `NEEDS CLARIFICATION` remained in the spec. The decisions below resolve the technical choices. Constitution is an unfilled template, so `AGENTS.md` is used for gates.

## R1. Where the feature lives
- **Decision**: new bundled app `apps/legal_hold`, shipped disabled, modelled on `apps/files_reminders` (AppInfo/Controller/Db/Listener/BackgroundJob/Command/Migration/Service).
- **Rationale**: FR-045 requires disabled-by-default; FR-048 requires zero change for non-held accounts. An app boundary gives both.
- **Alternatives**: put code in core `lib/` (rejected: always active, enlarges core); extend `files_trashbin` only (rejected: cases, search, delivery unrelated to trash).

## R2. Capturing deletes and overwrites, and pausing expiry
- **Decision**:
  - Delete: a storage wrapper registered from `legal_hold` (`Filesystem::addStorageWrapper`, same mechanism as `files_trashbin/lib/Storage.php`) with priority below the trashbin wrapper, applied only to home storages of held accounts. On `unlink`/`rmdir`/`rename`-overwrite it copies each affected file's content to the preservation store *before* delegating. Preserving before deleting means a failure to preserve aborts the delete rather than losing data.
  - Overwrite: listener for `BeforeNodeWrittenEvent` (public, already dispatched) plus the same wrapper's `fopen`/`file_put_contents` write path for non-Node writers; previous content is copied before the write.
  - Expiry pause and "empty trash" veto: add two small additive, backward compatible events/hooks: `Expiration::isExpired` consults an `IsExpiryPausedEvent`-style check (trash and versions) and `Trashbin::delete`/`deleteAll` and `Storage::deleteVersion` dispatch a before-delete veto. Because preserved copies are held in the preservation store (not the trash), the trash may be emptied in the custodian's view without losing data; the veto is for *pausing expiry of pre-existing trash items* (US2 scenario 4), which the spec requires to stay.
- **Rationale**: the existing trashbin has no veto and the versions app has no pause; a minimal hook avoids copying their expiry logic. Wrapper keeps capture below any entry point (WebDAV, OCS, occ, sync, shares).
- **Alternatives**: rely only on trashbin (rejected: users can skip trash with `X-NC-Skip-Trashbin`, quota-driven expiry, `occ trashbin:cleanup`); DB triggers (rejected: not portable, no file content).
- **Risk to verify in implementation**: files owned by a held account but deleted by a share recipient (wrapper must key on file owner, as `Trashbin` does via `getOwner`).

## R3. Immediate hold, cross-process
- **Decision**: hold lookup is a single indexed DB query on `legal_hold_held` (primary key `user_id`) at each mutation, memoised only for the duration of one request and only for *positive* results. No `ICache`/APCu for negatives. Hold placement commits before the API call returns.
- **Rationale**: FR-011 and the edge case on processes/caching; releases may lag (assumption: over-retention acceptable) so release uses a nightly sweep plus immediate row deletion.
- **Alternatives**: distributed cache with invalidation (rejected: invalidation race could lose data).

## R4. Preservation store and quota
- **Decision**: store copies in `IAppData` folder `legal_hold/preserved/<user>/<fileId>/<n>`, with a DB row per copy (checksum SHA-256, size, original path, time, reason). Since app data is not in the user's home storage, quota and the user's reported storage are unaffected (FR-016). Resolution is by `(user_id, file_id)` so renames/moves do not matter (FR-013).
- **Alternatives**: keep items in the user's trash (rejected: counts towards quota, visible to custodian, expirable, emptiable); hardlink/ref copy (rejected: object stores differ).
- **Low storage**: a failed copy is reported to admins via notification and logged; per spec the custodian's operation is not blocked. Open design point: which wins when preservation fails; decision is to fail the delete only for storage errors on *write*, otherwise proceed and alert, since FR-012 says deletion "MUST work as usual". Record as risk; revisit in review.

## R5. Silent hold invisibility
- **Decision**: the hold marker is a restricted system tag (visible=false-for-users via `userVisible=false, userAssignable=false`) assigned only to files with preserved copies; hidden from custodians by default tag semantics and filtered for eDiscovery managers through a `legal_hold` Files filter. No notifications, activity, quota or trash messages are emitted for silent holds; preservation code paths produce no user-facing events. Logs of the custodian-visible kinds (activity, audit) are never written for silent holds in the custodian's feed; admin audit is admin-only.
- **Rationale**: FR-021/FR-026. Tag assignment itself fires activity events in `systemtags`; the plan requires suppressing activity for this tag via the existing `ISystemTagManager` visibility rules and verifying in the quickstart silent-hold walk.
- **Alternatives**: custom DB marker rendered in Files via DAV prop (rejected: needs new DAV plugin and Files UI wiring for filtering when tags already filter).

## R6. Authorization model
- **Decision**: `CaseAccessService::require(Case, user, level)` where level is `member` or `owner`; admins pass both; failure raises a uniform `OCSNotFoundException`/404 so existence is not revealed. Called first in every controller method (AGENTS.md rule). Delegated section via `IDelegatedSettings` gives eDiscovery managers; creation requires admin or membership of a delegated group (checked via `IGroupManager` + `AuthorizedGroupMapper` from `settings`).
- **Guest members**: the app registers with `IAppManager` restrictions; FR-008 handled by a listener that grants the app to members regardless of group restrictions (via `IAppManager::isEnabledForUser` override listener, verify availability during implementation).

## R7. Search
- **Decision**: iterate custodians one at a time inside `SearchJob` (`QueuedJob`, re-queued per custodian for progress and resumability). For each source use `OCP\Search\IProvider`/`IFilteringProvider` with `IUser` = custodian; provider ids `files`, `calendar`, `contacts`; available properties come from provider `getSupportedFilters()` / `FilterDefinition`. Truncation (cursor not exhausted or limit hit) or exceptions mark the custodian incomplete with reason.
- **Rationale**: spec dependency says account-scoped providers exist.
- **Alternatives**: direct DB queries (rejected: bypass of provider logic).

## R8. Item reference and viewer
- **Decision**: reference `<source>:<userId>:<itemId>`; `source` is `files`, `calendar` or `contacts`; `userId` is percent-encoded so that a `:` in a user ID cannot create extra separators; `itemId` is the numeric file ID or the URL-encoded provider item key. Any reference not splitting into exactly three parts is rejected. Detail in [contracts/item-reference.md](contracts/item-reference.md).
- Resolution requires case access and current custodian (FR-033); files fall back to preserved copy by `(user_id, file_id)`.

## R9. Review tags
- **Decision**: own table `legal_hold_tag` keyed by `(case_id, item_ref, tag)`; default tags are seeded per case. Not system tags (these would be global).

## R10. Exports
- **Decision**: `ExportJob` streams entries into a ZIP via `ZipStreamer`-style writer already in core (`OC\Streamer`/`ZipResponse` machinery is private; use PHP `ZipArchive` on a temp file then store in `IAppData`). Entry names sanitised (strip `..`, leading `/`, control chars) and deduplicated with numeric suffix. CSV load file written with `fputcsv`; cells starting with `= + - @ \t \r` are prefixed with `'`. Checksums computed while streaming. Retention via `ExportExpiryJob` (daily). Download controller streams from app data and checks case access every request.

## R11. Notices
- **Decision**: `NoticeJob` (`QueuedJob`) per custodian-case, sends `INotification` (`notifications` app, optional) and email via `IMailer`/`IEMailTemplate`. Reminders via a `TimedJob` (hourly) comparing `last_notice_at` against 14/90 day config. Acknowledge button links to an authenticated route requiring `IUserSession` user == custodian. The notice reads only its own case row.

## R12. Delivery and SSRF
- **Decision**: `DeliveryJob` uses `IClientService` with `allow_redirects=false` and a loop that follows redirects manually, validating each hop with `IRemoteHostValidator::isValid`; unapproved destinations always validated, approved on-prem destinations only allowed to the approved host (compared by lowercase host and resolved IP) plus public addresses. S3 via the vendored AWS SDK with the same endpoint check. Retries via `IJobList` re-add with backoff (1m, 5m, 30m, 2h, 6h, then every 6h) until 24h elapsed. Response stored truncated to 4096 bytes (non-text replaced by hex length note). Credentials via `ICrypto::encrypt`, never returned.
- **Alternatives**: rely on the default client's `nextcloud.allow_local_address` only (rejected: global switch, cannot be per destination).
- **On-prem approval**: `onprem_requested` flag by members; `onprem_approved` settable only by admin endpoint.

## R13. Logging
- **Decision**: append-only `legal_hold_log` (no update/delete mapper methods; mapper interface exposes insert and select only; rows only deleted when the *case* is deleted by admin, after an admin-audit entry). Admin audit via `OCP\EventDispatcher` `CriticalActionPerformedEvent`, already consumed by `admin_audit`.

## R14. Hold on account deletion
- **Decision**: listen to `BeforeUserDeletedEvent`; throw to block deletion initiated by admin/API while held (FR-020). External deletion (LDAP sync) is not blockable; `UserDeletedListener` rewrites preserved rows to `orphaned` and keeps data until release.

## R15. Telemetry
- **Decision**: opt-in metrics exposed through the existing server-telemetry hook if present; otherwise a documented occ/OpenMetrics-style provider. Lowest-priority; recorded as a follow-up if no hook exists.
- **Implementation finding (T102)**: no server telemetry or metrics hook exists in `lib/public` or `lib/private` (searched for "telemetry"), so no `MetricsProvider` was added. Follow-up: once the server offers an opt-in metrics extension point, report open cases, held accounts, preserved bytes, median search duration per source, incomplete-custodian share and deliveries per destination type through it.
