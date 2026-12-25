# Research: Data Rooms

No `NEEDS CLARIFICATION` remained in the Technical Context; the items below are the design decisions that resolve open questions in the spec. Decisions were made without stakeholder input and should be confirmed in review.

## R-1 Where the feature lives
- **Decision**: New bundled app `apps/dataroom`, shipped but disabled (listed in `core/shipped.json` `shippedApps` only; not in `defaultEnabled`/`alwaysEnabled`). Satisfies FR-047 and "app not enabled → nothing visible".
- **Rationale**: Matches how `files_reminders`/`webhook_listeners` are packaged; keeps core untouched.
- **Alternatives**: Extending `files_sharing` (rejected: couples to share-link semantics, large blast radius); external app (rejected: spec says bundled, ships with NC 36).

## R-2 Access model: no public share link
- **Decision**: Rooms do not create `IShare` link shares. Visitors use a dedicated surface `/apps/dataroom/r/{roomToken}` with its own session. Content is read server-side via `RoomFileAccess`, which resolves a file id through the stored *access user's* (the owner of record) user folder and verifies the node lies under the room folder.
- **Rationale**: A public link share grants file-level WebDAV/`/s/` access to the whole subtree and cannot express per-group grants or View-only (FR-013/FR-014). Own surface makes the guard the single choke point.
- **Alternatives**: One link share per room with an app-level filter (rejected: spec's resolved PRD conflict — link possession would reach everything, and public WebDAV exposes originals); one link per bidder (rejected: the problem being solved).
- **FR-002**: At creation, require `Node::isShareable()`/`PERMISSION_SHARE` for the creator plus `IShareManager` rule that sharing is not disabled for the user. If the access user later loses the folder, the room fails closed (visitors see "unavailable"); ownership transfer re-points the access user to the new admin only if that admin can share the folder, else transfer is refused.

## R-3 Single authorisation gate
- **Decision**: `VisitorAccessGuard::authorize(request, roomToken, objectRef, needLevel)` is invoked first in every visitor controller method. In one DB round-trip-set per request it verifies: room exists and is Open and `now < deadline` (computed from stored UTC deadline, FR-020/SC-007); session valid and unexpired (12 h); participant still exists and group still exists; current NDA version accepted (except NDA/sign-out routes); grant for the object's nearest granted ancestor ≥ needed level. All failures for ungranted or nonexistent objects return an identical 404 body (Story 3.2).
- **Rationale**: Nothing is cached between requests, so removal/close/grant-removal deny the very next request (FR-020, edge cases). Deadline is evaluated on request, never by cron (Story 6.3); `RoomScheduleJob` only emits `room.closed` and ends sessions as housekeeping.
- **Alternatives**: Cache authorisation in the session (rejected: violates "very next request").

## R-4 Non-enumerable identifiers
- **Decision**: Everything visitor-visible uses random 128-bit URL-safe tokens: room token, per-visitor document/folder handles. Handles are derived as `HMAC(serverSecret, roomId|participantId|fileId)` truncated, so they are stable per visitor, scoped to one visitor, and reveal neither counts nor ids; resolved by recomputing over the visitor's granted nodes. Group and participant database ids are never sent to visitors; leads address participants by random `publicId` that is verified to belong to the lead's own group.
- **Rationale**: Story 3.4/3.5. **Alternatives**: autoincrement ids (rejected, PRD flaw); plain file ids (rejected: enumerable).

## R-5 Sign-in codes without enumeration
- **Decision**: `POST /r/{token}/code` always returns the same body and status. Work is made constant-time-ish: for non-invited addresses a dummy code is generated and hashed and the same rate-limit/lock counters are kept in a keyed-hash table (`HMAC(email)`) so "pause" behaviour is identical. Codes: 6 digits from `ISecureRandom`, stored hashed (`IHasher`), 10-minute expiry, single use, superseded by newer code. Email sending is queued after the response is returned (`IMailer` in a deferred callback / `QueuedJob`) so timing does not leak. Throttling: `ILimiter`/`IThrottler` per IP plus per-address counters; 5 wrong codes → 15-minute pause for that address key (same for invited and non-invited).
- **Rationale**: FR-016–FR-018. **Alternatives**: magic link (rejected: spec mandates code).

## R-6 Rendering and watermarking
- **Decision**: `RenderService` produces page images. Stage A (shareable, un-watermarked): PDF/image/Office → page PNG/JPEG via the existing core preview pipeline (`IPreview`, which already converts Office through the configured provider) cached in the app data folder keyed by `fileId + etag/version + page + width`; invalidated on file change (etag in key + listener deletes old keys). Stage B (per view, never cached): `WatermarkService` composites the diagonal text (from the template, visitor identity always appended if `{email}` missing) with Imagick, then streams the result. Downloads: PDF re-rendered page by page with watermark into a new PDF; images watermarked and re-encoded; Office → converted PDF watermarked; others streamed original (only with Download grant).
- **Rationale**: Meets SC-003 via shared Stage A while FR-031/FR-035 hold (each response is individually watermarked; shared cache only reachable via the guard). Responses are `Cache-Control: private, no-store`.
- **Alternatives**: Cache watermarked pages per visitor (rejected: storage blow-up, stale after template change); client-side CSS watermark (rejected: not in downloads, strippable).
- **Open risk**: Imagick PDF support requires Ghostscript; if missing the viewer falls back to file card + clear admin setup check (to be recorded in tasks).

## R-7 Room index
- **Decision**: Index number derives from position: persisted sibling order in `dataroom_index_order` (parent file id, child file id, position); unordered children appended by name. Numbers computed on read by `IndexService`; no stored numbers. Export per requester is built from the already-filtered granted tree (numbers from the full tree, FR-037), with a generation timestamp (FR-038).
- **Alternatives**: store numbers (rejected: drift when files move).

## R-8 Activity and metrics
- **Decision**: `dataroom_events` append-only table; page views logged by a heartbeat endpoint (`POST …/progress`) giving pages and seconds; preview-as-group bypasses logging by using a distinct deal-team code path with a `preview` flag that `ActivityService` rejects. Counters for FR-050 are derived from tables plus a `first_page_ms` column on view events.
- **CSV/XLSX**: `CsvSanitizer` prefixes cells starting with `= + - @ TAB CR` with `'` (FR-041), used by both exports.

## R-9 PDF/XLSX export of the index
- **Decision**: Reuse libraries already vendored in `3rdparty`/`composer.lock` if present (check at task time); otherwise generate XLSX with a minimal in-house OOXML writer (zip of fixed XML parts, small) and PDF with Imagick/ a minimal text PDF writer. No unvetted new package is added; if a library is required, verify it on Packagist and propose it separately.
- **Rationale**: AGENTS.md forbids unverified dependencies.

## R-10 Webhook delivery and SSRF
- **Decision**: One webhook per room (columns on room). Events enqueue `dataroom_webhook_deliveries`; `WebhookDeliveryJob` (QueuedJob) posts via `IClientService` which already applies `RemoteHostValidator`/DNS pinning and redirect host checks (`allow_local_remote_servers`). Instance-admin "permitted destinations" setting is an allowlist of hosts passed with `nextcloud.allow_local_address=true` only when the host exactly matches the allowlist after resolution check. Retries at +1, +10, +30 minutes (3 retries over 30 min), then dropped with `failed` status shown to admins. Signature header `X-DataRoom-Signature: sha256=<hmac>` of the raw body; secret stored with `ICrypto`, write-only. Test event is synchronous with a 5 s timeout and 2 KiB response excerpt.
- **Alternatives**: reuse `webhook_listeners` (rejected: it is for server events and admin-created tokens, different security model).

## R-11 Lifecycle, owner removal, cleanup
- **Decision**: States in DB; `RoomScheduleJob` (TimedJob, 1 min) opens by `open_at`, closes after deadline (emit `room.closed`, delete sessions). Listeners on `UserDeletedEvent`/`UserChangedEvent`(enabled=false) reassign ownership to the oldest remaining room admin and notify instance admins via `INotificationManager` when none remains. Listeners on node deleted/renamed/moved remove or keep grants per spec. Room deletion removes DB rows and cache files in one transaction/ordered cleanup; folder untouched.

## R-12 UI integration contexts
- **Decision**: Files: `registerFileAction` "Turn into data room" (visible only when app enabled, user allowed, node has share permission). Room admin page `/apps/dataroom/room/{id}`. Visitor SPA served from the visitor surface. Not exposed to Smart Picker, reference providers, search providers or sharing UI, because visitor content must not be referencable by other contexts.

## R-13 Delivery slicing (PR-size gate)
- **Decision**: Recommend a design ticket, then PRs: (1) app skeleton + rooms/groups/grants + preview-as-group + admin settings; (2) visitor sign-in/NDA/viewer/watermark/downloads + isolation tests; (3) leads/My team + lifecycle; (4) activity + webhook + CSV; (5) index + exports.

## R-14 Admin, audit
- **Decision**: `Settings\Admin` implements `IDelegatedSettings` (section "Data rooms"); settings stored in app config. Audit: dispatch app events consumed by a listener in `admin_audit` if a public hook is lacking, else log through `ILogger` with the audit logger (`OCP\Log\Audit\CriticalActionPerformedEvent`), covering FR-049.
