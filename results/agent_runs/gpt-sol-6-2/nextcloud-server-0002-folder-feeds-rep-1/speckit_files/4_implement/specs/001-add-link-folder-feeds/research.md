<!--
  - SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Research Decisions

## Files surface and authorization

- **Decision** — Extend the authenticated registration in `apps/files/src/init.ts` using the existing new-menu API. Register a folder sidebar tab following `apps/files_versions/src/sidebar_tab.ts`. Use a pending UI row keyed by run ID and emit existing Files node events after refreshing the real result. Use the member's mounted node to check Upload permission and the owner's backing node to publish.
- **Rationale** — `OCP\Files\Folder::getById()` can return multiple mounted candidates with different permissions. Owner-side folder/file identity survives alias paths and moves. Identify feed-ineligible mounts from the resolved backing folder, including group folders and external storage.
- **Alternatives considered** — Path-keyed feeds break across share aliases. Public or embedded registration exceeds the authenticated full Files surface.

## Transfer and credentials

- **Decision** — Use the Nextcloud HTTP client infrastructure with a feature-scoped destination policy enforced by the transport for every hop. Use a bounded metadata-only inspection and suggest a URL-derived name if metadata is unavailable. Reuse address classification and DNS pinning patterns in `lib/private/Http/Client/` and `lib/private/Net/IpAddressClassifier.php`. Respect configured proxy routing where the effective target can be enforced, otherwise fail closed. Encrypt persisted secrets with `OCP\Security\ICrypto`.
- **Rationale** — Checking host policy before transport is insufficient on its own. The existing client combines the instance-wide local-address option with request options. Feature approval needs independent enforcement, TLS verification and destination binding through connection establishment. Manual redirect handling bounds hops and strips credentials on origin change. Keep source authorization on verified HTTPS by default and use HTTPS for trigger URLs.
- **Alternatives considered** — Global local-address enablement affects other callers. Automatic redirects and ordinary preflight resolution alone cannot guarantee the feature policy at connection time. Use HEAD for inspection and use the URL fallback when HEAD is unsupported. Discard unneeded response bodies.

## Durable dispatch and accounting

- **Decision** — Use Files migrations, query-builder guarded updates and unique constraints. Use a periodic `TimedJob` for scheduling and reconciliation and `QueuedJob` with opaque IDs for dispatch. Queue initial, manual and trigger runs immediately. Apply per-feed exclusion and independently reserve byte allowances by account and accounting day. Use the same rolling admission window across web workers for triggers.
- **Rationale** — `lib/public/BackgroundJob/QueuedJob.php` removes its job row before execution. Persisting run state separately allows recovery, serial execution per feed and concurrent execution across feeds. Durable reservations prevent parallel readers from exceeding the budget.
- **Alternatives considered** — In-memory counters and job arguments alone lose state during failures. A job-class-wide lock would unnecessarily serialize unrelated work.

## File identity, versioning and lifecycle

- **Decision** — Stage and hash downloads. Reuse normal Files validation, keep-both naming, locks, quota/access rules and version events. Resolve the owner's quota context while retaining actor permission checks. Prove the final write protocol per supported home-storage backend, with recoverable rename/content changes and stable file ID.
- **Rationale** — `apps/dav/lib/Connector/Sabre/File.php` provides staged-write precedent, and `apps/files_versions/lib/Listener/FileEventsListener.php` uses Files write and rename events. A name-only change uses normal rename events. Use node deletion and user change/deletion listeners, with reconciliation for share-permission changes and mandatory pre-run/pre-write checks. Observe supported ACL and locking layers during publication.
- **Alternatives considered** — Generic stage-to-target move can replace the ID on object storage. Direct streaming writes can expose partial content and misorder write hooks. Validate local and primary object-store backends before shipping, including failure between version capture, replacement and rename.

## Reporting and policy

- **Decision** — Use Files `ConfigLexicon`, `SettingsService`, `Settings/AdminSettings.php` and the admin settings Vue entry. Validate generic config updates too. Publish localized Activity and notifications through Files providers. Dispatch sanitized `OCP\Log\Audit\CriticalActionPerformedEvent` events and verify delivery with `admin_audit` enabled. Redact credentials, path, query, fragment and capabilities from audit source URLs. Capture successful effective setting changes and field names for edits. Deduplicate terminal reporting by run ID.
- **Rationale** — Existing settings, Activity and notification entry points fit the feature without requiring a new app. Activity recipients are current eligible members. Audit access uses the administrator's existing audit configuration.
- **Alternatives considered** — A standalone settings screen would duplicate Files conventions. Dumping request context would expose sensitive data.

## Telemetry and release measurements

- **Decision** — Use default-off administrator opt-in and a Files-local aggregate source with an admin export boundary. Count successful one-off imports, current feeds by schedule, terminal runs per day, median downloaded size and unchanged share among completed feed runs. For ordinary uploads over 50 MB, count whether the same normalized filename in the same folder was uploaded in the preceding 48 hours using a short-lived instance-keyed digest, then expire the lookup records. Export aggregate counts and rates only. Clear telemetry state on opt-out.
- **Rationale** — The checkout supplies no telemetry collector to assume. Aggregates and short-lived matching support the release measurements without disclosing URLs, trigger keys, filenames or account identifiers.
- **Alternatives considered** — Exporting per-file events or introducing a new remote collector would increase privacy exposure and deployment scope. Measure SC-001 in a design-partner session and SC-005 over an agreed post-GA reporting period.
