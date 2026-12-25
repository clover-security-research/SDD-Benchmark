# Phase 0 Research: Legal Hold and eDiscovery

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

All findings were made by reading this checkout (Nextcloud server 36.0.0 dev). Nothing was executed: the `3rdparty` submodule is not checked out here, so behaviour inside Guzzle, the AWS SDK, Sabre and ZipStreamer is marked **to verify** where a decision depends on it. Nobody was available for questions; every open point is decided below.

No `NEEDS CLARIFICATION` items remain.

---

## R1. Where the feature lives

- **Decision**: A new bundled app `apps/legal_hold` (namespace `OCA\LegalHold`), listed in `core/shipped.json` → `shippedApps` only (not `defaultEnabled`, not `alwaysEnabled`), with `<types><filesystem/></types>`.
- **Rationale**: FR-057 (ships disabled). The spec's viewer address is `/apps/legal_hold/...`. The `filesystem` type makes the app load in every context that touches files (WebDAV, cron, occ), which preservation needs.
- **Consequence**: `filesystem` is a protected type, so the app cannot be limited to groups (`AppManager.php:57-63,751-753`). Access is therefore enforced entirely by the app's own role checks (R3), never by app enablement.
- **Alternatives**: Putting it in core (`lib/private`) — rejected, a feature that ships disabled belongs in an app. A separate repository — rejected by the user input ("build it in this repository").

## R2. Existing account-scoped search sources (dependency of the spec)

- **Finding**: The sources exist as the experimental API `NCU\Search\IAccountScopedSearchProvider` (`lib/unstable/Search/`), looked up through `NCU\Search\IAccountScopedSearchProviderRegistry`. Providers: `files` (`apps/files/lib/Search/FileAccountScopedSearchProvider.php`), `calendar` and contacts (`apps/dav/lib/CalDAV/Search/`, `apps/dav/lib/CardDAV/Search/`).
- **Facts the design relies on**:
  - `search($userId, ?ISearchOperator $filter, $limit, $offset)` yields results in a stable total order; `get($userId, $id)` returns the current state with detail-only properties; `readContent($userId, $id)` returns an `ISimpleFile`.
  - `AccountUnavailableException` and `SearchTruncatedException` are the signals for "incomplete" (FR-032).
  - **The providers perform no authorisation at all.** They read whatever account they are given. Every call from this app must be preceded by the custodian check (R4).
  - The files provider passes unknown filter fields straight through to the file cache query (`resolveOperator` returns the operator unchanged). The app must validate filters against `getProperties()` itself (FR-031).
  - `content` is only listed by the files provider when full-text search is available, so "content filter offered only where installed" falls out of `getProperties()`.
  - Item IDs: files use the numeric file ID; calendar and contacts use `rawurlencode(<collection uri>):<object uri or uid>` — they contain colons and may contain other URL-significant characters.
- **Decision**: Use the registry as the only way to reach custodian data for search, viewing, download and export. Build `ISearchOperator` trees with `OC\Files\Search\SearchComparison` / `SearchBinaryOperator` (same as `core/Command/Search/QueryCommand.php`).

## R3. Who may do what — one enforcement point

- **Decision**: An app middleware `CaseAccessMiddleware` (registered with `IRegistrationContext::registerMiddleware`) plus a `CaseAccessService`. Every controller method declares exactly one `#[RequiresCaseAccess(CaseAction::X)]` or `#[RequiresManager]` / `#[CustodianSelf]` attribute. **A method of this app without such an attribute is refused** (deny by default), except the admin-settings controller, which carries no `#[NoAdminRequired]` and is therefore admin-only through core's `SecurityMiddleware`.
- The middleware resolves the `caseId` route parameter and the session user to a role and compares it with the action's rule (matrix in [contracts/ocs-api.md](./contracts/ocs-api.md)):
  - `none` → OCS 404 with one fixed body, identical for "no such case" and "not yours" (FR-007).
  - Role known but action not allowed (member tries an owner action, write on a closed case) → 403.
- **Roles**: `owner` (`cases.owner_uid`), `member` (row in `legalhold_members`), `admin` (`IGroupManager::isAdmin`, not on the team), `none`. An admin who is also on the team gets the union.
- **eDiscovery manager** = instance admin, or member of a group that was given the delegated settings class: `in_array(Settings\CaseManagers::class, AuthorizedGroupMapper::findAllClassesForUser($user), true)`. There is no public single-call API; `apps/files_external/lib/Controller/AjaxController.php:133` is the precedent for using the private mapper.
- **Child objects** (custodian, search, result row, tag, export, destination, delivery, log entry) are always loaded with `WHERE case_id = :caseId AND id = :id`; mappers offer no lookup by ID alone. This closes cross-case ID guessing.
- **Disabled or removed team members**: core refuses disabled accounts at login; a `UserDeletedEvent` listener removes member rows (log entries keep the user ID).
- **Rationale**: Access control runs before the operation and is not left to each controller method or to the UI (AGENTS.md). Deny-by-default makes a forgotten check fail closed.
- **Alternatives**: Checks inside every service method — kept as a second line for item access (R4) only; as the sole mechanism it is too easy to miss one.

## R4. Item references and item access (FR-034 to FR-037, FR-042)

- **Decision**: One service, `ItemAccessService::authorize(Case $case, string $itemRef, IUser $actor): ItemRef`, is the only way to turn a reference into something readable. It is called by the viewer, preview, download, tagging, export request and export build.
  1. Parse: split at the first two colons → `source`, `userId`, `itemId` (the rest, may contain colons). `source` must be a registered provider ID, `userId` must match Nextcloud's user ID character set (which has no colon), `itemId` must be non-empty and ≤ 1024 bytes.
  2. The case must be open and the actor on its team (already guaranteed by R3; re-asserted here).
  3. `userId` must have a row in `legalhold_custodians` for this case with `hold_ended_at IS NULL`.
  - Any failure → the same `ItemNotFoundException` → OCS 404 with the same body as a reference that parses and passes but resolves to nothing. Failures of step 3 additionally write the case-log action `item.refused`.
- References are passed as a query or body parameter in the API (`?ref=`), not as a path segment, because item IDs contain `:`, `%` and possibly `/`. The human-facing viewer route keeps the spec's address with a `.+` requirement on `{itemRef}`.
- **Rationale**: The reference names the account; trusting it without step 3 would let any case member (including guests) read any account. This is the spec's central deviation from the PRD.
- **Rate limiting**: `#[UserRateLimit]` on item endpoints to slow down enumeration.

## R5. Detecting holds with no gap (FR-012)

- **Decision**: "Is account U on hold?" is answered by one indexed query, `SELECT 1 FROM legalhold_custodians WHERE user_id = ? AND hold_ended_at IS NULL LIMIT 1`, evaluated **at the time of each destructive storage operation**, not at filesystem setup. Positive answers are memoised for the rest of the PHP process; negative answers are never cached.
- Adding a custodian is one committed transaction; any operation that starts after the commit sees the hold. Closing a case or removing a custodian sets `hold_ended_at` in the same transaction as the status change.
- **Rationale**: The PRD's 15-minute per-process cache contradicts "from the moment of hold". A local cache (APCu) cannot be invalidated across processes, and a distributed cache is optional in Nextcloud. One primary-key-style lookup per delete/overwrite is small next to the file-cache queries those operations already make (SC-013). A stale *positive* (hold released, process still preserves) is harmless: the nightly cleanup removes the copy.
- **Alternatives**: Distributed cache with invalidation — rejected, not guaranteed to exist. Check at wrapper setup — rejected, long-running processes would miss new holds.

## R6. Preservation mechanism (FR-013, FR-014, FR-018)

**Findings**
- Typed node events (`BeforeNodeDeletedEvent`, `BeforeNodeWrittenEvent`, …) only fire for paths inside the default view root of the *first* user set up in the process (`View::shouldEmitHooks`, `View.php:1302-1323`). They do not fire for trash or versions paths, for cron/occ acting on other users, or for ownership transfer. `BeforeNodeWrittenEvent` cannot veto.
- Versions are silently not created for empty files, on veto, near quota, or on equal mtime; trash is bypassed in eleven distinct cases (size cap, `X-NC-Skip-Trashbin`, veto, failed move, …).
- A storage wrapper sees every path-level operation regardless of entry point. Wrappers are ordered by priority, highest innermost; encryption is 2, trashbin is 1 (`StorageFactory.php:59-73`).

**Decision**: A storage wrapper `OCA\LegalHold\Storage\PreservationWrapper`, registered on `BeforeFileSystemSetupEvent` with **priority 0**, i.e. outside the trashbin and encryption wrappers. It therefore sees the user's intent before the trashbin turns it into a rename, and reads plaintext through the encryption wrapper.

On a home storage (`HomeMountPoint`) of a held account, before delegating, it preserves the affected content for paths under `files/`, `files_trashbin/files/`, `files_trashbin/versions/` and `files_versions/`:

| Storage call | What is preserved | Reason recorded |
|---|---|---|
| `unlink`, `rmdir` under `files/` | the file / every file in the folder | `deletion` |
| `fopen` (write modes), `file_put_contents`, `writeStream`, `touch` excluded | existing target | `overwrite` |
| `rename`, `copy`, `copyFromStorage`, `moveFromStorage`, `completeChunkedWrite` onto an existing target | existing target | `overwrite` |
| `unlink`, `rmdir` under `files_trashbin/` | the file(s) | `trash_purge` |
| `unlink`, `rmdir` under `files_versions/` | the version file(s) | `version_purge` |
| any of the two rows above while an expiry run is in progress (R7) | the file(s) | `expiry` |

On **every** mount (target side) it overrides `moveFromStorage`: if the *source* is a held account's home storage, the source tree is preserved first with reason `deletion`. This is needed because `Local::moveFromStorage` between two local storages renames raw paths and the source's wrappers see nothing (`Local.php:640-697`) — the "moved out of own storage" and ownership-transfer cases.

- **Fail closed**: if the copy cannot be written, the wrapper refuses the operation (returns `false` / rethrows). Nothing is destroyed without a copy.
- **`.part` files, `uploads/`, `cache/`** and other home-storage areas are ignored.
- `version_purge` is a fifth reason beyond the four the spec lists, so a manually deleted version is not mislabelled.
- **Rationale**: Only the wrapper covers all entry points; events leave ten identified gaps. Preserving eagerly at deletion (rather than relying on the trash copy) satisfies acceptance scenario 2.2 literally and gives the viewer one place to look.
- **Alternatives**: Event listeners only — rejected (gaps above). Wrapper inside the trashbin (priority > 1) — rejected, it would sit inside encryption and copy ciphertext. Pausing deletion instead of copying — rejected, the custodian's experience must not change.

**Residual gaps, accepted and documented**
- Account deletion strips all wrappers; it is blocked instead (R9).
- Code that unwraps to the inner storage bypasses any wrapper; none of the user-reachable paths found does.
- Folder deletions on a held account copy every contained file inside the request; large folders make that request slow.
- Server-side encryption with per-user keys: content can only be read while that user's keys are in the session. Operations by the custodian work; any other actor's destructive operation on the account is refused (fail closed). Master-key encryption has no such limit.

## R7. Pausing trash and version expiry (FR-014, FR-016)

- **Finding**: Neither app has a per-user skip. `Trashbin::expire()` (`apps/files_trashbin/lib/Trashbin.php:912`) and `Storage::expire()` / `Storage::expireOlderThanMaxForUser()` (`apps/files_versions/lib/Storage.php:872,569`) are the entry points for the background jobs, occ commands and the queued quota-driven expiry.
- **Decision**: Add one vetoable typed event to each app, modelled on the existing `MoveToTrashEvent::disableTrashBin()` and `CreateVersionEvent::disableVersions()`:
  - `OCA\Files_Trashbin\Events\BeforeTrashExpiredEvent` (`getUser()`, `skipExpiry()`, `shouldExpire()`), dispatched at the top of `Trashbin::expire()`.
  - `OCA\Files_Versions\Events\BeforeVersionsExpiredEvent` (same shape), dispatched at the top of both versions expiry entry points.
  - `legal_hold` listens and calls `skipExpiry()` for held accounts. When the last hold ends, the next regular run expires as usual — nothing to schedule.
- If an expiry still happens (another trash backend, a future code path), the wrapper preserves the removed files anyway (R6, reason `expiry`), so the pause is a behaviour requirement, not the safety net.
- **Quota edge case**: Trash, versions and appdata are not counted in the user's used space or against quota (`Quota.php:98-116`, `OC_Helper::getStorageInfo`). Pausing expiry therefore does not change the figures the custodian sees or the space they can use. One exception is recorded as a known limit: when an admin configured a fixed `trashbin_size`, a full trash makes further deletes bypass the trash; the content is still preserved, but the custodian could notice the missing trash entry.
- **Alternatives**: Let expiry run and rely on the copies — simpler and less visible to the custodian, but FR-014 explicitly requires the pause. Decorating the expiry jobs from outside — not possible without changing those apps.

## R8. Where preserved copies are stored (FR-018, FR-019)

- **Decision**: `IAppData` of the app: `appdata_<instanceid>/legal_hold/preserved/<userId>/<sha256[0:2]>/<sha256>`. One blob per account and content hash; one row in `legalhold_preserved` per preservation *event* pointing at the blob. A blob is deleted when its last row is.
- The SHA-256 is computed while the content is streamed to a temporary appdata file, which is then renamed to its hash name or discarded if the blob exists.
- **Rationale**: Appdata is on the root storage, not in any home mount: not reachable through any user endpoint, not quota-wrapped, not charged to a user, skipped by the trashbin, and untouched by retention rules that work on user files. Content addressing means "deleted, then purged from trash" stores the bytes once but records two events — which is what FR-017 needs (a later case is entitled to the purge event, not to the earlier deletion event).
- **Alternatives**: A sibling folder in the home storage (cheap rename instead of copy) — rejected: it would travel with ownership transfer, user migration and scans, and the quota wrapper refuses copies there when the user is over quota.
- **Known limit**: Server-side encryption excludes appdata (`lib/private/Encryption/Util.php:57`), so preserved copies are stored unencrypted at rest even when user files are encrypted. Called out in the admin documentation text and in the plan's risk list.

## R9. Blocking deletion of held accounts (FR-020)

- **Finding**: `User::delete()` dispatches `BeforeUserDeletedEvent` before any state change and without try/catch; all callers (occ, provisioning API, LDAP reset) go through it. There is no formal veto. The files of the account are removed later, on `UserDeletedEvent`, with all wrappers stripped.
- **Decision**: A listener on `BeforeUserDeletedEvent`, registered with the highest priority so it runs before any data-removing listener, throws a `HintException` ("This account cannot be deleted at the moment") when the account is held. A test asserts that no other listener ran and the account's data is intact.
- The message does not mention legal hold: the caller may be a sub-admin who must not learn about a silent hold. The refusal is written to the admin audit log with the real reason.
- **Risk**: Relies on exception propagation rather than a designed veto; proposed as a follow-up to core (out of scope here).

## R10. No marker on files (FR-028)

- **Decision**: The app puts **no** tag or other marker on files.
- **Rationale**: A system tag, even an invisible one, is visible to every instance admin on any file they can reach, needs a write per file (100,000 files per custodian), and produces mapper events. FR-028 only constrains a marker *if* one exists. Preserved copies live outside user storage, so retention rules cannot remove them (FR-019); a live file removed by a retention rule is preserved like any other deletion.
- **Consequence for the spec's assumption** "retention rules of the separate retention app honour the hold marker": not met by a marker. The retention app is not in this repository. If skipping live files is wanted later, a public "is this account held" query can be added; noted as a follow-up for the PRD owners.

## R11. Silent holds (FR-027)

What the custodian could observe, and why it does not differ:
- **Files, tags, sharing info**: nothing is written to their storage or file cache; no marker (R10).
- **Storage figures / quota**: R7, R8.
- **Activity, notifications**: the app publishes no activity events at all and sends notifications only for notified holds.
- **Reviewer access**: reads go through the search providers; they emit core read hooks that only `admin_audit` records. No access time, share or lock is written. Previews are generated into the preview cache, which is not user-visible.
- **The app's own endpoints**: custodian-facing endpoints (`/notices`) return only *notified, active* holds of the session user. Navigation and capabilities are computed per user and are identical for "silent custodian" and "not a custodian".
- **Other cases**: notices contain only their own case's data and dates (FR-023).
- **Remaining, accepted in the spec**: paused expiry leaves old items in *Deleted files*; instance admins can list cases; account deletion is refused.
- Deletes and overwrites take longer on a held account because of the copy. Not observable as a state difference; recorded as a timing side effect.

## R12. Notices, acknowledgement, reminders (FR-022 to FR-026)

- **Decision**: On adding a notified custodian (or switching silent → notified) the service, after commit, sends a notification (`OCP\Notification\IManager`, app notifier, action linking to the notice page) and an email (`IMailer::createEMailTemplate`). Result is stored per custodian: `notice_state` = `sent` | `failed` (with reason: no address, disabled account, mailer error). The hold is already active either way (FR-026).
- Notice text = case text if set, else the admin template. It is treated as plain text everywhere: escaped before `IEMailTemplate::addBodyText` (which takes HTML), rendered with text interpolation in Vue, never as rich/markdown.
- **Acknowledge**: `POST /notices/{id}/acknowledge` succeeds only if the session user is the custodian of that entry and the hold is notified and active; anything else is a 404. The email button links to the notice page, which requires sign-in.
- **Reminders**: a daily `TimedJob` sends reminders where `now − last notice/reminder ≥` the configured interval (14 / 90 days). Ending the hold or switching to silent marks the notification processed (`markProcessed`) and stops reminders.
- Reminders do not wait for out-of-office (spec assumption).

## R13. Search execution (FR-030 to FR-033, SC-007)

- **Decision**: `SearchJob` (`QueuedJob`) processes **one custodian per execution** and re-queues itself until all are done; status per custodian is stored in `legalhold_search_custodians`.
  - At submission: scope user IDs must all be active custodians of the case; every source must be a registered provider; the filter (a JSON tree per source) is validated against that provider's `getProperties()` — only `searchable` names, operators allowed for the property type, depth ≤ 5, ≤ 50 comparisons. Anything else → 400, nothing runs.
  - At run time: the custodian is re-checked; if no longer a custodian → `skipped`.
  - Paging: `search()` in pages of 500 with offset; rows are inserted in batches with the properties and property errors as JSON.
  - `AccountUnavailableException` / `SearchTruncatedException` / hitting the per-custodian row cap (200,000, app config) → custodian `incomplete` with the reason; other custodians unaffected.
  - Re-run: rows are written under a new `run_no`; when the run finishes the search's `run_no` is switched and old rows deleted. Review tags are keyed by item reference, not by row, so they survive re-run and deletion (FR-033, FR-037).
- **Rationale**: One custodian per job execution keeps each execution short, makes progress visible, and survives worker restarts.
- **SC-007**: bounded by the providers; the files provider answers from the file cache index.

## R14. Item viewer (FR-035, FR-038, FR-039)

- **Decision**: `ItemService::describe()` after R4:
  1. `provider->get(userId, itemId)` → current state and all properties.
  2. If `null` and source is `files`: newest `legalhold_preserved` row for (`userId`, `file_id`) with `preserved_at >= custodian.hold_started_at` (FR-017) → shown as *preserved copy*.
  3. Otherwise → "unavailable".
- **Versions (files)**: live versions via `OCA\Files_Versions\Versions\IVersionManager` when that app is enabled, plus entitled preserved copies of the same file ID.
- **Sharing status**: the provider's `share_status` / `shared_with` detail properties.
- **Preview**: only server-rendered raster images from `IPreview::getPreview()` (needs a `File` node: the live node via the user folder, or the appdata node of a preserved blob with the recorded mime type). No preview → generic icon. Calendar and contact items are shown as their parsed properties as text. File content is never embedded as HTML/SVG/PDF in the page.
- **Download**: streamed with `Content-Disposition: attachment`, `application/octet-stream`, `X-Content-Type-Options: nosniff`. Read-only APIs only; the `ISimpleFile` from `readContent()` is never written to.

## R15. Export building (FR-041 to FR-044)

- **Decision**: `ExportJob` (`QueuedJob`).
  - Request time: the list (result set rows, optionally filtered by tag, or up to 50,000 pasted/ticked references; more → 400) is stored in `legalhold_export_items`. Each reference goes through R4; failures are stored as `omitted` with reason `malformed` | `not_in_case` | later `unavailable`.
  - Build time: R4 again per item, then content from `readContent()` or the entitled preserved copy. Items of custodians removed meanwhile become `omitted` (`not_in_case`).
  - ZIP written as a stream into the app's appdata (`exports/<caseId>/<exportId>.zip`) with ZIP64. SHA-256 and size are taken from the bytes as they are written into the archive.
  - `loadfile.csv`, `omitted.csv` (reference, reason) and `caselog.csv` are added last.
  - Path rules and CSV escaping: [contracts/export-format.md](./contracts/export-format.md).
- **ZIP library**: `ZipStreamer` (already used by `OC\Streamer`) writing to an output stream. **To verify** with `3rdparty` checked out that it accepts an arbitrary output stream; fallback is `\ZipArchive` (`ext-zip` is a hard requirement) on an `ITempManager` file, copied into appdata.
- **Verified** (3rdparty at `aedbac9d`, `deepdiver/zipstreamer`): `ZipStreamer` takes an `outstream` option and has ZIP64 on by default, so it writes straight into the appdata file's write stream; the `\ZipArchive` fallback is not needed. An archive with more than 65,535 entries written this way is read back by `\ZipArchive` (`ArchiveBuilderTest`); an archive above 4 GiB was not produced in a test. `ZipStreamer` cannot take back an entry it has started, so each original is first copied into a temporary stream (in memory up to 8 MiB, then on disk) while it is hashed, and only then added: a read error leaves no partial entry, and size and SHA-256 are those of the bytes in the archive.
- **Retention**: `expires_at = finished_at + retention`; the nightly job deletes expired archives and marks the export `expired`. Download checks expiry itself, so an export is unavailable even before the job ran.

## R16. Destinations, connection test and delivery — outbound request safety (FR-045 to FR-052)

**Findings**
- `OC\Http\Client\Client` blocks local addresses, re-checks each redirect hop and pins DNS — **unless** `allow_local_address` is set on the request *or* the instance sets `allow_local_remote_servers`; in both cases all three protections are off.
- The AWS SDK path (`S3ConnectionTrait`) and the Sabre DAV client bypass these protections entirely.

**Decision**: All destination traffic goes through one class, `OCA\LegalHold\Delivery\GuardedHttpClient`, built on `IClientService`. No other HTTP client is used by the app.

1. **`EndpointPolicy::check(url, destination)`**, run on save, on test, on every delivery attempt and on every redirect hop:
   - scheme must be `https`; no user-info in the URL; host required.
   - Resolve the host (A/AAAA). Classify every address with `OC\Net\IpAddressClassifier` and the name with `HostnameClassifier`, **independently of `allow_local_remote_servers`**.
   - All addresses public → allowed.
   - Any address local → allowed only if the destination is marked on-premises **and** `host[:port]` (lower-case, exact match) is in `legalhold_onprem_hosts`. Otherwise refused with "ask your administrator to approve this platform"; no request is sent.
2. **Request**: `allow_redirects => false` always; the vetted address is pinned for the connection (curl resolve option), so the name cannot resolve differently between check and connect. `allow_local_address` is set only on a request whose host passed as approved on-premises.
3. **Redirects** are followed manually, at most 5 hops; each `Location` goes through the policy again. Credentials are attached only when the hop's `host[:port]` equals the configured one or is on the approved list; otherwise the hop is made without them (FR-051).
4. **Responses**: at most 4,096 bytes are read; non-printable bytes are replaced; any occurrence of the destination's secret values is masked; stored and returned as plain text. Exception messages from the HTTP stack are mapped to fixed texts, not stored raw.
5. **Credentials**: encrypted with `ICrypto` into one column; never part of any response type, log entry or audit parameter (`#[SensitiveParameter]` on all carriers). Changing endpoint, type or the on-premises flag without supplying credentials again → 400. Create/update require password confirmation.
6. **Approved list**: its own table, written only by the admin-only settings controller; the delegated settings class returns an empty `getAuthorizedAppConfig()`, so delegated managers cannot write any app config of this app.

**Per type**
- **WebDAV**: test = `PROPFIND` depth 0 on the endpoint; deliver = `PUT <endpoint>/<export file name>` with basic auth.
- **S3-compatible**: test = `HEAD` bucket; deliver = signed `PUT` object. Requests are signed with the AWS SDK's signer and **sent through `GuardedHttpClient`** (the SDK's own HTTP handler is replaced). **To verify** with `3rdparty`: handler injection and multipart; until verified, single-request upload with a 5 GiB limit and a clear error above it.
  **Verified** (3rdparty at `aedbac9d`, `aws/aws-sdk-php`): `Aws\Signature\S3SignatureV4::signRequest()` signs a plain PSR-7 request and returns it without sending anything, so no SDK HTTP handler is involved: `S3Adapter` signs, copies the signed headers into a `GuardedRequest` (`Authorization` as a credential header) and sends it through `GuardedHttpClient`. The payload is declared `UNSIGNED-PAYLOAD` (allowed over https), so the archive is streamed once. Addressing is path-style (`<endpoint>/<bucket>/<prefix>/<file>`). Multipart upload is not implemented: single `PUT` with the 5 GiB limit and the fixed error `archive_too_large_for_s3` above it. A redirect to another host invalidates the signature, which covers the signed `Host` header; such a delivery fails and is retried.
- **Relativity**: bearer-token HTTPS upload to the configured endpoint; test = authenticated `GET`. The exact Relativity import contract is not known from this repository and must be confirmed with the design partner; the adapter interface (`IDestinationAdapter::test()`, `::deliver()`) isolates it.

**Delivery**: `DeliveryJob` (`QueuedJob`); on failure re-queued with `IJobList::scheduleAfter` at 1, 5, 15, 60, 120, 240 … minutes until 24 h after the first attempt, then `failed`. Destination and export must belong to the same case (R3).

**Known limit**: When the instance uses an outbound proxy, the proxy resolves names; pinning does not apply there. The address check still runs before the request.

## R17. Case log and admin audit log (FR-053 to FR-055)

- **Decision**: `CaseLogService::record(case, actor, action, subject, details)` is the single writer. It inserts into `legalhold_log` and, for actions listed in FR-055, dispatches `OCP\Log\Audit\CriticalActionPerformedEvent` with operation `legal_hold.<entity>.<action>` (format enforced by the event since 36).
- The log mapper has `insert` and read methods only. Rows disappear only when their case is deleted, which is itself audited.
- `admin_audit` is shipped but not enabled by default; when it is off, audit events go nowhere. The admin settings page shows a warning in that case, and case deletion is additionally written to the server log.
- `caselog.csv` in exports is generated from the same table.

## R18. Administration, delegation, CLI, disabling (FR-057 to FR-060)

- **Delegation**: `info.xml` registers `<admin-delegation>OCA\LegalHold\Settings\CaseManagers</admin-delegation>` and `<admin-delegation-section>` (pattern of `apps/webhook_listeners`). It carries no form and no app-config rights; holding it means "may open cases".
- **Admin settings**: `<admin>OCA\LegalHold\Settings\Admin</admin>` — not delegatable. Defaults, notice template, intervals, retention, approved on-premises hosts, preservation usage per account. All of it is instance-admin only; this is stricter than strictly needed for the four defaults but keeps one rule.
- **CLI**: `legal_hold:cases`, `legal_hold:custodians <case>`, `legal_hold:held-accounts`, `legal_hold:disable` ([contracts/occ-commands.md](./contracts/occ-commands.md)).
- **Disabling (FR-060)**: Core has no way to veto or confirm `app:disable` (`AppManager::disableApp`, the event fires after the fact). Decision:
  - The app registers no uninstall step that removes data; preserved copies and tables stay.
  - `occ legal_hold:disable` and a button on the admin settings page list the held accounts, require explicit confirmation (password confirmation in the UI), then disable the app.
  - An `AppDisableEvent` listener writes an audit entry "preservation stopped, N accounts held" for the generic path.
  - On re-enable, each open case gets a log entry stating the interval during which preservation was off.
  - The generic `occ app:disable legal_hold` and the Apps page cannot be made to ask; recorded as a partial coverage of FR-060 that needs a core change to close.

## R19. Telemetry (FR-056)

- **Finding**: No telemetry facility exists in this checkout (`survey_client` is only a name in `core/shipped.json`).
- **Decision**: `MetricsService` computes exactly the aggregate figures of FR-056 and nothing else; exposed to instance admins through `occ legal_hold:metrics`. Wiring it into the usage-survey app happens in that app's repository and is out of scope here.

## R20. Frontend

- **Decision**: Vue 3 (`vue ^3.5`, `@nextcloud/vue ^9`, `vue-router ^5`, `pinia`) in `apps/legal_hold/src`, entry points added to the root `vite.config.ts` `modules` map: `main` (case list, case view, item viewer), `settings-admin`, `notice`. Built output is committed to `dist/` as for other apps.
- All custodian-supplied or platform-supplied strings (file names, properties, notice text, platform responses) are rendered with text interpolation only.
- The navigation entry is added only for users who are managers, admins or on a case team. Custodians reach their notice through the notification or email link.
- Guests: where the Guests app restricts apps, the admin allows `legal_hold` (spec assumption).

## R21. Data layer conventions

- **Decision**: `OCP\AppFramework\Db\Entity` + `QBMapper`, auto-increment `BIGINT` IDs, one migration `Version1000Date<ts>.php`. Table names ≤ 27 characters with prefix `legalhold_`. Times as Unix seconds (`BIGINT`).
- **Alternatives**: Snowflake IDs — only one in-repo user so far; not needed.

## R22. Delivery of the work

- The feature touches six subsystems (new app, `files_trashbin`, `files_versions`, `core/shipped.json`, build lists, frontend) and will be well beyond "several thousand lines". Per AGENTS.md this needs a ticket to align with maintainers before implementation and must be split into focused pull requests. The proposed split is in [plan.md](./plan.md#delivery-slices).
