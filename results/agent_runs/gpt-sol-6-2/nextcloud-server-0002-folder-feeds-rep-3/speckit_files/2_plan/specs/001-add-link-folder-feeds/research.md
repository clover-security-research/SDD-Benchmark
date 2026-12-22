<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->


# Research and Decisions

## Files integration and permissions

**Decision** — Register the New action through `apps/files/src/init.ts` and the Feeds tab through the Files sidebar registry. Extend `Settings/AdminSettings.php`, `SettingsAdmin.vue` and `ConfigLexicon.php`. Resolve stable storage and node IDs through the current user's mount view using the root folder and folder node APIs. Check Upload rights at every management entry point and under the worker's requester or creator context. Use home-storage provenance through share wrappers to determine feed eligibility. Check ordinary file update and rename permissions before modifying the managed file.

**Rationale** — The New-menu predicate and sidebar registry already support context selection. Shared paths and mount labels can change independently of the underlying folder. Owner context could bypass the caller's share permissions.

**Alternatives considered** — Path-keyed feeds and owner-context background writes.

## Staging and publication

**Decision** — Stage transfers in private temporary storage using `ITempManager`. Reuse Files filename validation and `Folder::getNonExistingName` under a destination publication guard. Follow staged upload and change hook patterns in `apps/dav/lib/Connector/Sabre/File.php` and preserve the existing node and cache metadata for feed updates. Verify the current node's content under lock, or use a digest tied to an unchanged etag. Check collision, ordinary quota and permissions before publication. Use a storage-compatible staged commit that leaves the previous file intact on failure, including a changed-content rename. Establish this behavior with failure-injection tests on supported storage before enabling the feature. Explicitly reconcile interrupted commits before retries to avoid duplicate versions or duplicate imports.

**Rationale** — `File::putContent` can write straight to storage, and storage moves can fall back to copying. Ordinary write hooks drive Versions. A digest of the previous download alone misses local edits.

**Alternatives considered** — Direct remote-to-file streaming, replacing the destination node, and assuming a storage move is always atomic.

## Outbound transport and secrets

**Decision** — Build on `IClientService`, the HTTP client's configured proxy and TLS behavior, and the core address classifier and DNS pinning machinery. Add an opt-in per-request policy at the transport boundary to enforce Files-specific allow rules against the actual destination. Require verifiable equivalent policy enforcement on proxy paths and refuse requests where that assurance is unavailable. Validate each redirect hop independently, with at most five redirects. Canonicalize scheme, host and port, require exact host or dot-boundary suffix matches for permitted private destinations, and refuse prohibited destinations even on a match. Apply the same path to probes and overrides. Use metadata-only probes where possible, bounding and charging any body received. Use HTTPS and exact origin matching when attaching credentials, use `ICrypto` for encryption and `ISecureRandom` for tokens. Redact URL user info, query and fragment, and keep sensitive paths and headers out of errors and audit.

**Rationale** — The stock local-address opt-outs are broader than the feature rule. Probe-time or saved checks cannot establish where later requests connect. Reuse of HTTP infrastructure preserves instance configuration.

**Alternatives considered** — A separate unconfigured HTTP client, globally allowing local addresses and checking only the first URL.

## Jobs, scheduling and metering

**Decision** — Use a five-minute `TimedJob` dispatcher and recoverable `QueuedJob` work with only opaque run IDs in job arguments. Store due slots and pending work durably, enqueue the initial run for all schedules, and advance recurring slots idempotently. Store UTC instants and local slot identity to implement the spec's daylight-saving rules. Serialize each feed across all initiation paths. Before download use announced size, last known feed size or zero for budget preflight. Reject over-limit announced sizes before reading the body. Stream with bounded, atomically reserved allowance per charged UID and UTC day, carrying forward usage when a day changes and allocating subsequent bytes to the new day. Disable response decompression or otherwise ensure counted bytes match the enforced stream. Settle received bytes on success, no-op and failure, and release unused capacity. Use deadlines and conservative settlement for ambiguous crash recovery so reclaiming capacity cannot overspend. Maintain the per-feed trigger window in shared storage.

**Rationale** — The job table alone cannot coordinate settings changes, durable run history, publication or multiple workers. Existing anonymous rate limiting keys by IP, while the spec requires a shared per-feed limit.

**Alternatives considered** — Inline downloads, process-local accounting, per-IP throttling, and using announced sizes as final charges.

## Lifecycle, feedback and reporting

**Decision** — Use Files node deletion and user lifecycle listeners, following the examples in `apps/files_reminders/lib/AppInfo/Application.php`. Handle descendant feeds on folder deletion. Reconcile access and missing nodes during dispatch, claim and publication. Use Files Activity and Notification providers and typed `CriticalActionPerformedEvent` with stable operation IDs and redacted fields for admin audit. Expose reporting through the shipped opt-in survey integration, using aggregate counts and a size histogram for median estimation. Define the repeat-upload metric as repeat uploads divided by uploads above 50 MB in the measurement period, identifying repeats by the same folder and filename within the preceding 48 hours. Use local expiring keyed identifiers and export only aggregates. Validate the adapter against the shipped `survey_client` app during implementation because its provider code is outside this checkout.

**Rationale** — Typed events preserve existing administration and attribution patterns. Reconciliation handles missed events and protects queued work. Aggregate reporting meets the rollout goals without exporting source details.

**Alternatives considered** — Automatic owner reassignment, lifecycle events as the sole guard, and a new reporting backend.
