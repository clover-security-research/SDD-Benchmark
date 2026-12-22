<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Research for Offboarding and Handover

## Application boundary and administration

**Decision.** Bundle an `offboarding` app, registered in `core/shipped.json` as shipped and default-enabled, with upgrade coverage from 35. Use existing Symfony OCC commands, PHP app bootstrap, OCS controllers, database migrations and query builders, Vue 3/TypeScript settings and Files extension points. Put narrow integration hooks in the subsystems that own the underlying resources.

**Rationale.** A separate app owns the durable plan and permissions while reusing Accounts, Files, DAV, authentication, notifications and Activity. Delegation should use the Settings framework. Resolve manager rights through the same server policy used for disabling the account, with a separate instance-admin check that takes precedence. Use a local user backed by the native account backend as successor.

**Alternatives considered.** Putting the workflow into Settings couples UI to execution. External orchestration cannot enforce Nextcloud storage permissions or report authoritative cutoff results.

## Cutoff timing and recovery

**Decision.** Store both local scheduling inputs and the UTC deadline. Use the system time zone, the specified DST rules, and an immediate effective deadline for today or earlier. Use a durable due-job dispatcher and an immediate job on save, with minute-level system cron for beta measurements. Serialize edits and the cutoff claim on the same per-leaver slot. Separate the immutable claim from worker leases, persist each step and item effect, and allow lost-worker recovery with fenced claims and reconciliation.

**Rationale.** A queue job can be lost, repeated, or outlived by its original worker. The plan, rather than the job payload, defines whether the step can run. Database transactions can cover local state changes, but file moves, email and HTTP deliveries need separate recovery rules.

**Alternatives considered.** Request-time cutoff and one long database transaction cannot handle large transfers or restart safely.

## Preview and private data

**Decision.** Use a recipient-scoped Files mount with server-side read and share permissions and a separate synthetic identity from the underlying owner storage. Gate every node, history entry and derived share on plan state, assignment and personal ancestry. For directories exposed through preview shares, enforce filtering on traversal and archive generation too. Record owned stable IDs and historical lineage so marks survive renames and apply to deleted entries and versions. Stream the personal ZIP via the existing Files archive facilities with a download-specific eligibility check.

**Rationale.** The mount exposes the same namespace in web and DAV-based clients. Privacy enforcement belongs below presentation and includes alternate access paths. Historic entries can lose live ancestry, so persistent lineage captured at marking and maintained across file events is needed.

**Alternatives considered.** A web-only listing leaves desktop and mobile uncovered. An ordinary share of the leaver's root grants broader access than the preview contract.

## Transfer and downstream effects

**Decision.** Reuse ownership transfer internals via a handover-specific execution adapter. Persist destination identity, item mappings and per-provider share outcomes. Preserve share identifiers and tokens where eligibility permits. Evaluate shared-group membership and group-admin roles at cutoff. Reuse the token wipe protocol, account controls, absence, Activity, notifications and mail. Generate PDF from the same aggregate report used by web and email. Use the verified Composer package `dompdf/dompdf` with local fonts and a fixed escaped report template, with remote resources, inline PHP and script execution disabled. Validate the resolved release and transitive dependencies in the server vendor build. [Packagist](https://packagist.org/packages/dompdf/dompdf)

**Rationale.** The existing transfer service embodies file and share behavior, but a single invocation is too coarse for the ordered steps and partial recovery. A server-rendered PDF gives recipients a downloadable, reproducible report.

**Alternatives considered.** Running the existing CLI verbatim would conflate files and shares and miss recovery checkpoints. Browser printing cannot guarantee the downloadable report contract across clients.

## HR protocol and retention

**Decision.** Use versioned JSON endpoints with per-connector HMAC authentication, bounded timestamp skew, encrypted signing secrets and constant-time comparison. Sign the exact method, request target, timestamp and body bytes. Match primary email using authoritative account/backend data with case-insensitive exact comparison and ambiguity detection. Keep permanent minimal event identity receipts while a connector exists and retain the newest 500 diagnostic event records independently. Protect destination configuration with delegated settings permissions, exact enrollment, and validation of each outbound redirect before issuing it. Explicit private destinations use administrator-pinned address enrollment and verified HTTPS.

**Rationale.** Separating the event receipt from the delivery log avoids reapplying a duplicate after log eviction. Stable destination IDs and connection-time validation keep the routing decision with administrators even if DNS or redirects change. Persist immutable status payloads and retry independently from cutoff.

**Alternatives considered.** Trusting caller URLs, caching DNS checks at setup, and deduplicating from the diagnostic log leave gaps in destination enforcement or event processing. An unsigned sandbox route is unnecessary because the settings preview can map without invoking the delivery processor.

## Repository integration details

- Accounts uses `apps/settings/src/sections/account-management/`. Reuse disable eligibility from `apps/provisioning_api/lib/Controller/UsersController.php::setEnabled`; resolve the separate Offboarding delegation through `IDelegatedSettings` and `IManager::getAllowedAdminSettings`.
- Register the mount as in `apps/files_sharing/lib/AppInfo/Application.php`. Adapt `TrashManager`, `IVersionManager` and DAV `VersionRoot` for plan-scoped reads. Trash original locations are paths, so retain verified historical lineage and fail closed for unattributable entries. Use `ZipResponse` and `Streamer` for bounded download processing.
- Stage the primitives in `apps/files/lib/Service/OwnershipTransferService.php`. The current operation also restores incoming and outbound shares and can absorb restore failures. Surface per-provider outcomes for handover. Use share manager/provider updates where they preserve identifiers.
- Use `RemoteWipe::markAllTokensForWipe` with wipe-only token handling, ordinary token invalidation for other credentials and `RememberLoginTokenMapper::deleteByUid`. Extend DAV `AbsenceService` with cutoff-instant, indefinite semantics while preserving ordinary finite ranges and events.
- Follow `apps/files_reminders/lib/BackgroundJob/ScheduledNotifications.php` and `IJobList::scheduleAfter` for scheduling. Follow Files Reminders for notification registration, Files Sharing for Activity and admin audit's `CriticalActionPerformedEvent` consumer for audit.
- Follow Webhook Listeners for delegated OCS settings, `ICrypto` and queued HTTP work. Implement bounded diagnostics and durable retries specifically for this feature. Follow the raw body handling in `apps/cloud_federation_api/lib/Controller/OCMRequestController.php` for exact-byte verification.
- Search both primary and system email config candidates, deduplicate user IDs and verify each authoritative effective primary address. `IUserManager::getByEmail` alone searches system email. Match identity before checking role eligibility.
- Activity, Notifications and Survey Client are listed as shipped but their app source is absent in this checkout. Test on the full distribution. Telemetry remains disabled when the opt-in or reporting provider is absent.
