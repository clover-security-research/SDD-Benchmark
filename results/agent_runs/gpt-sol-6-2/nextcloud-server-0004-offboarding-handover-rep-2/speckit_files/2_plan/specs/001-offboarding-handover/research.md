<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->
# Research decisions

## Authorization and scheduling

**Decision** — Reuse the disable policy behind `apps/provisioning_api/lib/Controller/UsersController.php` through a service callable outside a request. Apply the specification's offboarding-admin grant separately. Team-lead access requires both the `IUser::getManagerUids()` relationship and existing disable authority, plus the feature toggle. Dual-role actors can still qualify as delegated admins. OCC uses instance-level authority of the trusted server operator. Resolve time in the instance timezone, with the specified DST rules and immediate processing for today/past dates.

**Rationale** — Accounts manager metadata confers no disable permission in this checkout. Keep UI and server policy aligned via Accounts row actions and `IDelegatedSettings`. Combine a transactionally claimed plan with a durable indexed due scan using `IJobList` and native jobs. The scan recovers work missed between a save and queue dispatch. Admin-managed retries use the same executor and checkpoint.

**Alternatives considered** — Manager metadata alone would expand account control. A request-bound or queue-only cutoff can lose work on interruption.

## Files privacy and continuity

**Decision** — Use a successor root mount following `apps/files_sharing/lib/MountProvider.php`, with a storage and DAV authorization layer on listing, metadata, reads, history, downloads and share resolution. Tag derived shares and enforce the same eligibility at access time, including direct links and cached mount paths. Revoke their grants on cancellation, reassignment or exclusion, while preserving independent shares. Serialize privacy mutations with manifest creation and recheck privacy before serving entries. Expose eligible deleted files and versions as read-only virtual entries so generic clients can fetch them.

**Rationale** — `TrashManager` and `VersionManager` provide backend operations. Legacy original paths can be reused, so track lineage through move, delete and restore events and withhold uncertain history pending reconciliation. Cutoff must stop before transferring data if historical personal membership cannot be resolved safely. Use the core ZIP streamer and storage-level permissions. Record purged identities before removing live nodes and suppress ordinary trash creation for this purge. Reuse scoped operations from `apps/files/lib/Service/OwnershipTransferService.php` while preserving manual transfer behavior. Rebind share rows in place by provider and reconcile old/new IDs. Extend federated share updates to persist changed source IDs. Retain original public tokens and provider-specific identity, permissions and expiry.

**Alternatives considered** — The existing transfer orchestrator also processes incoming shares and catches share failures, which conflicts with consent and stepwise recovery. A browser-only preview cannot protect WebDAV, shared URLs or sync clients.

## Cutoff effects and reporting

**Decision** — Confirm backend disablement before proceeding. Request registered-device wipes and revoke other credentials while retaining the token state used by `lib/private/Authentication/Token/RemoteWipe.php` and `core/Controller/WipeController.php` solely for wipe acknowledgement. Extend `apps/dav/lib/Service/AbsenceService.php` and its storage/API to support an open end and exact cutoff instant while keeping existing finite absences. Use native group APIs and explicit per-grant privilege approval.

**Rationale** — Transactional outbox records, provider-level reconciliation and stable effect keys protect retries across storage and DB boundaries. Use idempotent notification objects and durable mail dispatch with stable message identity. Treat an ambiguous mail handoff as pending reconciliation and avoid blind resends. Enable recipient PDF download through the authorized report endpoint. Registry-verified [Dompdf](https://packagist.org/packages/dompdf/dompdf) is the proposed Composer dependency, with a reviewed compatible release, local fonts, escaped templates and remote resources, embedded PHP and script execution disabled.

**Alternatives considered** — Whole-cutoff rollback cannot restore externally visible effects or permanently deleted data. The existing PDF preview adapter reads PDFs, so a renderer is needed.

## HR and status integrations

**Decision** — Signed v1 requests, explicit normalized primary-email lookup, connector-scoped transactionally persisted receipts and outbound deliveries. Use `IUserConfig` primary-email search with a current primary getter check where complete, and paginated user lookup where needed. Check global uniqueness before connector scope. Use `ICrypto`, `ISecureRandom`, Nextcloud HTTP client and certificate facilities. Persist callback authority and revalidate the approved destination, redirects and resolved address policy per attempt. Apply the same protections when the global client permits local access.

**Rationale** — The standard user-manager email lookup searches the system-email preference. The native webhook job provides a client/job example, while connector delivery requires its own durable state and approval policy. Use Nextcloud notifications, mail, activity, typed event dispatch and admin audit listeners. Use the existing opt-in survey integration when installed to collect monthly aggregate counters via its collector boundary. Compute median lead time from anonymous duration buckets and remove user/plan IDs from exported metrics.

**Alternatives considered** — A shared credential or bearer event IDs lack request integrity and connector isolation. Inline callbacks couple HR acceptance to remote availability. Raw event export exceeds the telemetry scope.
