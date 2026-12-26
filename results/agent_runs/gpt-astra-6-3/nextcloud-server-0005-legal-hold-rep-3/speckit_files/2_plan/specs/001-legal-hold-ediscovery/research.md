<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Phase 0 decisions

## Authority and packaging
- **Decision** Use a shipped opt-in AppFramework app, delegation via OCP Settings IDelegatedSettings and a single case policy shared by HTTP and workers.
- **Rationale** core/shipped.json distinguishes shipping from mandatory enablement. Delegation grants creation only. The spec assumptions separate governance from operations.
- **Alternatives considered** Global manager access discloses unrelated matters. Session-only checks go stale in cron.

## Preservation and expiry
- **Decision** Register a home storage wrapper via BeforeFileSystemSetupEvent following apps/files_trashbin/lib/Listener/EventListener.php. Verify it runs outside trash interception. Serialize placement and mutation per owner. Keep immutable copies in private IAppData.
- **Rationale** Post-write events lose old bytes. Trash purge and automatic versions expiry also have independent entry points. A private, computed designation covers new files immediately without exposing tags.
- **Alternatives considered** Version history can expire. Asynchronous tagging leaves a protection gap. Retention is absent here, so require a companion consumer of the exclusion contract and an installed integration test before shipping.

## Discovery
- **Decision** Follow core/Command/Search/ProvidersCommand.php using NCU Search interfaces in lib/unstable/Search. Isolate experimental APIs behind one adapter. Use provider-native filters and read-only content.
- **Rationale** Providers guarantee stable offset ordering and expose property flags. Null from get can mean lost visibility. Require confirmed deletion evidence for fallback.
- **Alternatives considered** Unified search runs in interactive user context. Direct DAV queries duplicate provider scope rules.

## Production and transport
- **Decision** Use required ext-zip with private disk staging, PHP streams and OCP HTTP client with explicit redirect handling. Use ICrypto for secrets. Treat Relativity as an administrator-configured workspace upload endpoint accepting ZIP via bearer-authenticated PUT with authenticated GET for testing. Require endpoint compatibility validation during onboarding.
- **Rationale** Disk-backed entries bound PHP memory. The spec gives no universal Relativity API version or import workflow. An explicit receiver contract makes delivery testable.
- **Alternatives considered** In-memory ZIP creation scales with evidence size. Global local-address exceptions and automatic redirect forwarding cannot enforce destination boundaries.

## Audit and scheduling
- **Decision** Use transactional event records, durable dispatch and OCP Log Audit CriticalActionPerformedEvent with admin_audit enabled. Require the audit sink before accepting case work. Use persisted due times and Nextcloud jobs.
- **Rationale** Case deletion must leave an independent trail. Cron may repeat or run late.
- **Alternatives considered** Activity leaks silent holds. Queue payloads alone cannot represent cancellation or overdue retries reliably.
