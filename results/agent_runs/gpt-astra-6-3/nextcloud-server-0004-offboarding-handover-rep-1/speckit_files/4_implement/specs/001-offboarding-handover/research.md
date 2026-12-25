<!--
  - SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Phase 0 research and decisions

## Application boundary

**Decision** Use a shipped, default-enabled offboarding app following apps/webhook_listeners for registration, migrations, settings and queued delivery. Use Vue 3, TypeScript and root Vite entries. Expose narrow typed server capabilities where private operations are needed.

**Rationale** One app owns scheduling and recovery. Files, DAV and core retain control over their data. The checkout has no populated 3rdparty directory. Use a server-generated, paginated text PDF with embedded Unicode font and a verified compatible renderer selected from installed dependencies during implementation. If unavailable, require dependency and license review before adding one.

**Alternatives considered** Settings alone cannot own background execution. Browser print cannot guarantee a downloadable report for offline recipients.

## Authority and deadlines

**Decision** Share the disable predicate from apps/provisioning_api/lib/Controller/UsersController::setEnabled with the team-lead path. Use delegated settings for Offboarding and separate viewer checks. Resolve the configured instance zone once per explicit scheduling operation, default UTC. Reject nonexistent local times and choose the earlier instant for repeated hours.

**Rationale** An original creator may lose authority. Persisted UTC deadlines avoid recalculation at midnight. A one-minute time-sensitive TimedJob with indexed scans and prompt synchronous disable dispatch on immediate saves supports SC-02.

**Alternatives considered** Browser clocks and session-bound jobs fail for offline actors. A single transaction cannot roll back remote effects.

## Files and history

**Decision** Register an OCP Files Config IMountProvider with filtered storage, cache and DAV history adapters. Use ITrashManager and IVersionManager plus backend extensions for ancestry and permanent purge. Extract movement and share restoration primitives from apps/files/lib/Service/OwnershipTransferService.php behind its existing transfer entry point.

**Rationale** The service currently combines incoming shares with movement. Its default behavior cannot enforce the required order. A permission mask cannot hide descendants. Persist deletion-time lineage and resolve legacy trash by original location and available identity evidence. Quarantine ambiguous history from preview and block irreversible processing until reconciled.

**Alternatives considered** A copied tree becomes stale. Ordinary parent shares bypass descendant exclusions. Whole-account trash cleanup destroys unrelated work.

## Server integrations

**Decision** Coordinate disablement through core IUser and RemoteWipe. Mark wipe-capable devices before invalidating other tokens, retaining only wipe protocol access until acknowledgement. Extend apps/dav/lib/Service/AbsenceService and its readers with an exact start and nullable end. Publish through app notification, Activity, mail, event dispatcher and audit interfaces.

**Rationale** RemoteWipe::finish needs retained records. No registered devices is successful. DAV createOrUpdateAbsence currently uses bounded calendar dates.

**Alternatives considered** Revoking all records first loses wipe delivery. A distant end date violates indefinite absence.

## HR and recovery

**Decision** Use independent durable event identities, bounded delivery details and transactional outbox rows. Follow apps/webhook_listeners/lib/BackgroundJobs/WebhookCall.php for HTTP client and job integration. Bind callbacks to administrator-approved destinations including explicit internal origins and redirect tenants. Use a generic JSON preset and mapped nested JSON preset pending product examples.

**Rationale** Polling and replay protection must survive log eviction. Setup events have real effects. A callback must never inherit inbound credentials. Require maintainer agreement on destination policy, Setup, immediate preview and automatic delegation before building.

**Alternatives considered** Inline callbacks delay disablement. A truncated delivery table alone loses deduplication. Blind retries of non-idempotent external actions can duplicate effects. Reconcile provider state or require operator resolution of uncertain delivery before replay.

## Implementation decisions pending maintainer review

The opt-in implementation follows the proposed Setup behavior. Unsigned events in Setup can create real plans. A valid signature promotes the connector to Live. The successor receives immediate filtered access. Role delegation excludes instance administration. Callback destinations require approved HTTPS origins. Maintainers should explicitly review these four choices before rollout, particularly the consequences of a leaked Setup URL. No maintainer agreement has been recorded.

The app uses one initial migration for its tables. DAV uses its own version prefix (3000). Reports render pages with GD and the bundled Noto Sans font. This avoids a new package but produces raster text with limited glyph coverage and no searchable text. Font coverage and accessibility need review.
