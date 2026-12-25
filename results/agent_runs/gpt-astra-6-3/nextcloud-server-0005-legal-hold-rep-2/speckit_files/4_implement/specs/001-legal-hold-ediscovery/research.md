<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later -->

# Research for Legal hold

Decisions for server f8338cb584e. All design questions are resolved for planning. External integrations require deployment checks.

## Application boundary

**Decision** — Register legal_hold only in shippedApps in core/shipped.json. Use appinfo/info.xml, IBootstrap, AppFramework controllers, Vue entries in vite.config.ts and an IDelegatedSettings section with no writable instance keys. Keep global configuration admin-only. Provide a separate authenticated workspace for members including guests.

**Rationale** — Delegation grants case creation. Membership may exist without any settings rights. **Alternatives considered** — Admin-only pages exclude guests. Group-wide case access breaks isolation.

## Synchronous protection

**Decision** — Follow apps/files_trashbin/lib/Listener/EventListener.php and register a home storage wrapper through BeforeFileSystemSetupEvent before any holds exist. Order it outside trash interception and where logical file bytes are available. Use a shared owner lock and authoritative database reads on every mutation. Add explicit guards at trash and version cleanup paths listed in the plan.

**Rationale** — Existing sessions, collaborator writes and trash moves can bypass a UI or delayed flag. **Alternatives considered** — Ordinary versions coalesce writes and expire. Post-write events arrive too late. A visible system tag discloses silent holds. No retention app ships here, so require a provider consuming the exemption contract before enabling retention alongside holds.

## Collection and production

**Decision** — Use IRootFolder user folders and verify home storage and ownership after getById. Add principal-scoped keyset reads alongside apps/dav/lib/CalDAV/CalDavBackend.php and CardDAV/CardDavBackend.php. Use optional index adapters only with explicit account scope and completeness signals. Use ZipArchive as in lib/private/Archive/ZIP.php with private temporary storage and IAppData publication.

**Rationale** — getCalendarObjects and getCards lack cursor arguments. A worker needs resumable pages and native ICS/VCF bytes. **Alternatives considered** — Session-based unified search risks wrong scope and hidden caps. Building ZIPs in memory scales with evidence size.

## Outbound access

**Decision** — Use OCP HTTP client with automatic redirects disabled. Extend lib/private/Http/Client/DnsPinMiddleware.php as necessary for explicit approved internal address pins. Require admin-defined target profiles, including platform-specific upload and test paths and allowed redirect recipients. Validate against staging platforms before rollout.

**Rationale** — Client.php local-address permission alone cannot bind one destination to approved peers. **Alternatives considered** — Global local access and automatic credential forwarding grant excessive reach. A universal Relativity upload path cannot be assumed across deployments.

## Accountability

**Decision** — Persist a separate admin journal and forward CriticalActionPerformedEvent to the existing apps/admin_audit listener when enabled. Expose opt-in aggregate metrics through server metrics integration. **Rationale** — The optional audit app can be disabled and case deletion must leave history. **Alternatives considered** — Case rows alone disappear on deletion. Raw diagnostic payloads risk exposing evidence.
