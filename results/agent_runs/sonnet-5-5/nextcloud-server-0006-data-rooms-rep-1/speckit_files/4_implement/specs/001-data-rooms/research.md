# Research: Data Rooms

All items resolve decisions the spec left to planning (spec Assumptions) or technical unknowns. Findings about the repo were checked in this checkout.

## D1. Public access path: no ordinary link share
- **Decision**: Do not create `IShare` link shares. Visitors use app-owned routes and an app session; the app reads files itself after the access guard passes.
- **Rationale**: A link share exposes the whole folder through the public share page, public WebDAV and preview/download endpoints, none of which know about groups, NDA or View-only. Not having a token removes that class of bypass (FR-017, spec scenario 7) and leaves nothing to clean up on delete (FR-005).
- **Alternatives**: link share plus hooks/middleware on every share route (rejected: many routes, fail-open if one is missed); link share with an unguessable token only (rejected: spec forbids).

## D2. Reading files independent of the creator
- **Decision**: Store the room folder's file id and resolve nodes through `IRootFolder` by file id (`getFirstNodeById`/`getByIdInPath` against the mount cache), then verify the node's path is under the room root on every request. No per-request use of the creator's identity (FR-006).
- **Rationale**: Works for own, received-share and team folders without depending on the creator staying enabled. Creation-time checks (FR-001/FR-007): node is a folder, `isShareable()`, creator holds `PERMISSION_SHARE`, and for received shares the share attributes do not forbid download/reshare; the room never exceeds what the creator could share.
- **Risk / spike (first task)**: confirm `getFirstNodeById` on the root resolves nodes on received-share storages and team folders; if a storage cannot be resolved without a user context, creation is refused with a clear reason (spec allows this for non-personal owners).
- **Alternatives**: act as the folder owner via `getUserFolder` (breaks for team folders and disabled owners); service account (new privileged identity, rejected).

## D3. Grants and index
- **Decision**: Grants keyed by (room, group, folder file id). Effective grant = nearest ancestor grant between the node and the room root (child wins, may be lower). Resolved by `GrantResolver` walking parent ids; results memoised per request. Items outside the room root, or with no grant, return 404 identical to a missing item.
- **Rationale**: Matches FR-009/FR-012 and keeps grants following a renamed or moved-within-room item by file id; moved out of the room means refused, never widened.

## D4. Visitor authentication
- **Decision**: 6-digit code from `ISecureRandom`, stored as `IHasher` hash with expiry 10 min, single use, attempt counter per (room, address). 5 failures pause the address for 15 min, even for the correct code. `IThrottler` plus `#[AnonRateLimit]` per client IP. Uninvited and invited addresses take the same code path (including a dummy hash verification and a fixed-shape response) to avoid timing and content differences. Sessions: random 256-bit token, only its SHA-256 stored, cookie `HttpOnly; Secure; SameSite=Lax`, absolute 12 h lifetime; every request revalidates participant, group, room state and NDA version (SC-007).
- **Alternatives**: Nextcloud login sessions for visitors (rejected: they would be accounts); signed stateless tokens (rejected: cannot revoke on the next request).

## D5. NDA
- **Decision**: NDA text versioned by an integer incremented on change; acceptance row stores participant, version, timestamp, address. Guard rejects content routes unless acceptance for the current version exists.

## D6. Rendering and shared cache
- **Decision**: Pages are rasterised lazily, one page per request, to unwatermarked images stored in `IAppData` under `renderings/<fileId>/<etag>/<page>`. Cache contains no identity; it is only reachable through the guarded controller. Watermark is composited per response by `WatermarkService`. Images use the file's own preview path for image types; PDF via Imagick; Office via `IConversionManager` to PDF first (if no converter, show file card). `NodeChangedListener` and `PruneRenderings` delete entries when etag changes or the file is deleted. Responses carry `Cache-Control: private, no-store`.
- **Rationale**: Satisfies FR-023/FR-026: expensive work shared, identity never shared. 300-page documents never rendered whole.
- **Failure states**: corrupt, encrypted or oversized files give a failure state with no original content.

## D7. Watermark content
- **Decision**: Template with `{email} {group} {datetime} {room}`, rendered diagonally and tiled; `{datetime}` is the time of the page request. Placeholder values are escaped and length-limited. Group name in the watermark is visible only to that visitor.

## D8. PDF output and XLSX (dependency verification)
- **Decision**: Watermarked PDF download and index PDF/XLSX each sit behind an interface (`PdfWatermarker`, `IndexExporter`). Preferred approach for the watermarked PDF is to rasterise pages with the same pipeline and assemble an image-based PDF, which also removes selectable text and underlying content, using a small PDF writer. The `3rdparty` submodule is empty in this checkout, so no existing library could be confirmed; before adding anything, verify the package exists on Packagist, its licence is AGPL-compatible and it is maintained, and add it to the app's own `composer.json` or the repo's 3rdparty set as the maintainers prefer. Until verified, tasks must not hard-code a package name.
- **Alternatives**: overlaying text on vector PDF (rejected: watermark is removable and original text stays extractable); external binary tools (rejected: deployment burden).

## D9. Activity and audit
- **Decision**: Own table `dr_events` for room events (visitor events are not Nextcloud users, so core `IActivity` does not fit). Deal-team views read it with role check. Audit log uses `CriticalActionPerformedEvent` for the FR-034 actions and FR-033 setting changes, with secrets excluded. CSV export prefixes cells starting with `= + - @ tab CR` with `'`.
- **Time spent**: the viewer sends heartbeats per page; the server caps and attributes them to the session's participant only.

## D10. Webhook
- **Decision**: One webhook per room. Events written to `dr_webhook_deliveries` and delivered by `DeliverWebhook` (`QueuedJob`/`TimedJob` retry): attempts at about 0, 10, 30 minutes, then dropped and marked failed, visible to admins. Body JSON, header `X-DataRooms-Signature: sha256=<hmac>` when a secret exists. Secret stored with `ICrypto`, never returned by the API (only `has_secret`).
- **Destination policy** (FR-032): `WebhookDestinationValidator` resolves the host and always rejects loopback, link-local (including 169.254.169.254) and cloud-metadata ranges; private (RFC1918/ULA) ranges only if the admin setting `allow_internal_webhooks` is on. The check runs at save, at test, before each delivery, and on each redirect (redirects followed manually or via a Guzzle `on_redirect` callback). Core's `allow_local_address` option bypasses all local checks when set, so it is only passed after the app's own check has passed and the IP is pinned to the validated address to prevent DNS rebinding. `IRemoteHostValidator` is used for the default path.
- **Test event**: response body truncated to 2 KB.

## D11. Deadline and auto-close
- **Decision**: Deadline stored as UTC instant plus IANA zone id. `CloseExpiredRooms` (`TimedJob`, 60 s interval) closes rooms past deadline, deletes sessions, emits `room.closed`. Guard also treats a past deadline as closed, so access ends before the job runs.

## D12. Scope of integration contexts
- **Decision**: Deal-team UI integrates into Files (a file action "Turn into data room" on folders, plus an app page). Visitor UI is a standalone public-layout page. No Smart Picker, reference provider or Talk embedding in v1 (listed as excluded: visitor uploads, Q&A).

## D13. Admin settings and delegation
- **Decision**: Settings via `IDelegatedSettings` with its own section "Data rooms". Keys in app config: `enabled_for` (group ids, default all), `default_watermark`, `max_participants` (25), `max_groups` (50), `mail_sender_name`, `allow_internal_webhooks`. Changes are audited. App not in `defaultEnabled`.

## D14. Mail
- **Decision**: `IMailer` + `IEMailTemplate`; one invitation template used by both deal team and leads (FR-018); code mail contains only the code and expiry.

## D15. Team folders
- **Decision**: Supported when D2 spike passes for the mount; otherwise refused at creation with reason. Recorded here so tasks include the explicit test.

## Task outcomes (implementation)

### T001 spike: node resolution (D2/D15)
No PHP runtime was available in the implementation environment, so the throwaway integration test `apps/datarooms/tests/Integration/NodeResolutionSpikeTest.php` is committed but was not executed here. It must be run on a live instance (own folder, received share, team folder). `NodeResolver` is written to be robust either way: it first asks `IRootFolder::getFirstNodeById`, then falls back to `IUserMountCache::getMountsForFileId` and resolves the node through the user folder of a user that has the mount (the room owner first). Until the spike is confirmed on a live instance, own folders are the supported case; other mount types are expected to work through the fallback but are unverified. `RoomService::create` refuses folders whose root cannot be resolved by `NodeResolver`.

### T002 dependency verification (D8)
Checked on Packagist on 2026-12-24: `tecnickcom/tcpdf` 7.1.2 (LGPL-3.0-or-later), `setasign/fpdf` 1.9.0 (MIT), `mpdf/mpdf` v8.3.2 (GPL-2.0-only, not AGPL-compatible as a dependency decision without legal review), `phpoffice/phpspreadsheet` 5.13.0 (MIT, large), `openspout/openspout` v5.17.0 (MIT). All exist and are maintained. Decision: **no package is added**. The watermarked PDF is an image-based PDF whose container is written by a small in-app writer (`ImagePdfWatermarker`), the index PDF is a minimal text-only PDF written in-app and the index XLSX is written with `ZipArchive` (already required by Nextcloud). Both sit behind the `PdfWatermarker` and `IndexExporter` interfaces so a library such as `setasign/fpdf` or `openspout/openspout` can be swapped in later.
