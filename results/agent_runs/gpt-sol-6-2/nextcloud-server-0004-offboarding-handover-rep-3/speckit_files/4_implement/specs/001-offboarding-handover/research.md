<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Research

## Feature ownership and authorization

- **Decision** — Introduce a bundled, default-enabled `offboarding` app. Embed manager actions in the existing Accounts UI and use normal Nextcloud authenticated pages for My offboarding and connector settings. Put all plan authorization in the shared application service used by UI, jobs and HR. Use existing Accounts disable authority for scoped managers, with the team-lead toggle applied additionally. Check current authority on every request and scope operational retry to Offboarding delegates and instance admins.
- **Rationale** — `apps/settings/src/sections/account-management` owns Accounts. The app can own migrations, workflow, notifications and connector data while small server integration points keep policy checks on native entry points. CLI retry is an instance operator action.
- **Alternatives considered** — Implement everything in Settings or wrap account operations in an independent service. Both put workflow data and existing Files/share authority in separate application boundaries.

## Scheduling and recovery

- **Decision** — Persist UTC cutoff plus local day, time and zone snapshot. Use instance time and default 18:00. Resolve DST overlaps to the first occurrence and gaps to the first valid local minute. A future plan is scheduled until the successor first opens the preview, then in handover. Both states expose preview immediately. A date of today or earlier is due on acceptance. Persist due work atomically with the mutation and attempt immediate dispatch after commit. Use the background-job scheduler as a recovery path and an indexed due scanner with a one-minute interval and one-minute server cron for the beta target. Claim by transactional revision check and journal every effect independently of its containing step.
- **Rationale** — Native background jobs can run on multiple workers and storage and external effects can outlive a DB transaction. The finished result must be discoverable after a crash between effect and checkpoint. Queue early for the three-day reminder and invalidate outdated work on schedule changes.
- **Alternatives considered** — Request-bound cutoff and one transaction covering the run. Neither supports durable recovery from process loss across filesystems and external systems.

## Files preview, privacy and continuity

- **Decision** — Use a successor-scoped virtual read-only mount and enforce live eligibility in the storage and share access paths, including historical DAV endpoints. Scope derived shares to the plan and stable source identities, with read-only permissions and immediate revocation through the common eligibility guard. Extract reusable primitives from `apps/files/lib/Service/OwnershipTransferService.php` behind the existing manual interface. Use native providers to update shares in place and retain token identity. Migrate eligible trash through its own backend and transfer versions with verified lineage. Require an eligibility/provenance check and journaled source-to-destination identity mapping for each affected root.
- **Rationale** — A mounted tree is visible to ordinary Files clients. Existing Files transfer entry points in `apps/files/lib/BackgroundJob/TransferOwnership.php`, share mounts in `apps/files_sharing/lib/MountProvider.php`, and dedicated trash/version backends are integration points. Read-only permissions and hiding UI controls alone cannot uphold exclusion on independently addressed history and shares.
- **Alternatives considered** — Snapshot copies at scheduling, a writable ordinary share, or an isolated web preview. These cannot jointly provide live content, immediate revocation and the native client experience.

## Cutoff side effects and reports

- **Decision** — Validate successor, target storage and policy before starting destructive work. Use existing disable and credential APIs, disable access and mark registered device credentials wipe-only before invalidating ordinary credentials, preserving the protocol handshake. Use native user/group and absence services. Extend absence representation where needed for an indefinite period and validate existing consumers. Generate the report once from journal totals and dispatch channel-specific deliveries through an outbox. Use an isolated dependency-free fixed-layout PDF renderer with localized text handling. Give each email a stable message ID and record ambiguous SMTP acceptance for reconciliation, since transport and database commits cannot be made atomic.
- **Rationale** — Account disable can affect auth, sharing and storage lifecycle. Run access and continuity must be verified through actual protocols after disable. `lib/private/Authentication/Token/RemoteWipe.php` and `apps/dav/lib/Controller/OutOfOfficeController.php` define existing behavior to preserve.
- **Alternatives considered** — Treat disabling as complete credential revocation, use an arbitrary future date for indefinite absence, or attach HTML as a PDF. These leave functional requirements unfulfilled.

## HR processing and callbacks

- **Decision** — Use connector-scoped HMAC over the request, authenticated polling, encrypted server-side secrets, a durable event identity ledger, and an outbox for status transitions. Use separate authenticated setup routes for sample mapping. Resolve case-insensitive effective primary addresses with `IUser::getEMailAddress()` across all user backends, including disabled accounts for ambiguity. The preferred override replaces the system address for matching. Serialize production event acceptance, key rotation and connector state changes per connector. Restrict outbound HTTPS to exact approved destinations and validate every redirect and the actual address used for connection. Require an instance admin for specific internal middleware destinations.
- **Rationale** — Processing must remain idempotent after the 500-row delivery history rolls over. Existing Nextcloud HTTP, crypto, OCS and job facilities cover infrastructure needs. The destination policy needs its own service and a transport capable of enforcing validated resolution at connection time.
- **Alternatives considered** — Store deduplication only in the visible log, accept unauthenticated production samples, or delegate URL permission entirely to a generic HTTP client. These fail durable identity, state isolation or destination scoping.
