<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Folder feed design decisions

## Address policy and sign-in

**Decision.** Use the instance HTTP client with an explicit, request-scoped destination policy for metadata probes and downloads. Normalize the scheme, IDNA hostname and effective port. Accept only absolute HTTP(S) URLs. Reject userinfo and fragments. Anchor exact host comparisons and wildcard suffixes on DNS labels, excluding the wildcard apex. Disable automatic redirects and handle up to five relative or absolute Location hops. On every hop re-read the allowlist, check literals and all resolved addresses, bind the approved resolution to the actual connection, and preserve TLS hostname verification. With a resolving proxy require equivalent destination enforcement at the proxy or fail closed. Honor proxy exclusions and retain the default Nextcloud crawler identification. Use a 30-second connect timeout and no fixed total download timeout. A setup HEAD request may fail on sources that only support GET. Permit a policy-checked address with an explicit valid name when metadata is unavailable. Check actual GET headers again before reading the body.

**Rationale.** The existing client applies certificate, proxy and crawler settings. Its global local-address option takes precedence over a caller's false value, and allowing local addresses currently skips DNS pinning. Add an opt-in policy path that applies independently of the global flag and preserves existing callers. Bind Basic or bearer credentials to the original scheme/host/port and rebuild headers per hop. Never send saved credentials to a different origin, even when the destination is allowed.

**Alternatives considered.** Raw cURL duplicates instance configuration. A URL preflight alone cannot authorize a later connection. Setting the global switch admits destinations beyond the feed. See `lib/private/Http/Client/{Client,DnsPinMiddleware}.php` and `lib/public/Security/ICrypto.php`.

## Metering and recovery

**Decision.** Use short database transactions on the responsible person's instance-day bucket. Reserve the announced content length (otherwise last successful feed size, otherwise zero) before body consumption. Reject an over-limit estimate before a body fetch where HEAD supplies size, and check GET headers before accepting data. Consume bounded identity-encoded chunks against the reservation, obtaining extra credit before consuming more. Check both byte ceilings, including for chunked responses and a changed administrator limit. Request identity encoding and reject unsupported content encodings so the metered representation is unambiguous. Settle actual delivered bytes including declined, failed and unchanged transfers. Release unused credit. At midnight settle the old day and acquire new credit before further reads. A zero budget means unlimited daily credit while actual usage is still recorded.

**Rationale.** Short transactions admit independent feeds concurrently. Persist the run's progress and reserved amount. Fence expired workers before reclaiming their credit. If a worker dies between a read and its checkpoint, reconcile durable staged bytes plus the last checkpoint before release. Discard incomplete staging. Never charge a whole estimate as a successful transfer.

**Alternatives considered.** Checking a counter after the download allows simultaneous workers to exceed the shared budget. A database transaction spanning remote I/O blocks unrelated jobs.

## File identity and safe publication

**Decision.** Resolve the folder ID in the active creator's user filesystem, check effective create permission and the affected node's update/rename rights, and follow the shared mount to its backing storage for feed eligibility. Stage complete bytes privately with a streaming digest. Under a per-feed fence and Files write locks, revalidate account, folder, output, quota, policy switches and feed revision. Compare the staged digest against the current output. Reuse cached digest only if the file ID and ETag still match. Equal bytes require no Files operation, including rename. On first publication use the Files keep-both naming convention under conflict-safe creation. On refresh use the existing node and the normal Files overwrite/version path. For a changed run-name override move the same node after verifying the destination name is free. Coordinate the content update and rename under locks with rollback/reconciliation on failure.

**Rationale.** DAV's upload path already stages part files, checks locks, emits hooks and finalizes storage writes. Factor the needed storage-capability-aware publish operation from that path if necessary. Do not assume an arbitrary stream write is atomic. Verify backend finalization or provide recoverable rollback for each supported storage type. First-file creation on external mounts needs the same complete-file guarantee. The owner supplies storage quota, while the offline actor resolves permissions and pays the network budget. Validate version creation under the installed Versions backend, including rapid successive runs; explicitly preserve the prior revision when ordinary version coalescing would omit it.

**Alternatives considered.** Deleting and recreating an output invalidates shares. Blindly comparing to the last network download misses a user's intervening edit. See `apps/dav/lib/Connector/Sabre/File.php`, `lib/private/Files/Node/Folder.php` and `apps/files_versions/lib/Versions/`.

## Scheduling and access continuity

**Decision.** Use a timed dispatcher and persisted queued runs claimed by run ID. Compute daily and weekly occurrences in the saved IANA zone, skip duplicate occurrences at the autumn clock change and advance a missing spring time to the next valid local instant. Use separate workers and per-feed FIFO publication. Account/share/deletion listeners invalidate pending work promptly. A periodic reconciliation and execution-time checks cover group membership and backend changes without a usable event. Pause inaccessible creators' feeds even when trigger-only. Enumerate currently eligible folder members through effective shares for takeover notifications. Resume transfers accountability only for creator-access pauses.

**Rationale.** The jobs API supports execution without a browser or login session. The queue can recover lost wake-ups from durable state and enforce one scheduled run per occurrence. The initial run also applies to trigger-only feeds.

**Alternatives considered.** A timer per open browser cannot refresh offline. Ownership transfer without explicit resume loses the accountability requirement. See `apps/files/lib/BackgroundJob/`, `lib/public/BackgroundJob/IJobList.php` and `lib/public/User/Events/`.

## Triggers, audit and measurement

**Decision.** Use an unguessable capability and optional HMAC verified using the platform primitives on raw request bytes. Limit requests by a shared per-feed rolling-minute counter across clients. Maintain redacted operational audit separately from opt-in aggregate statistics. For the re-upload metric count ordinary uploads over 50 MB, marking one repeat if that upload's folder and filename occurred in the preceding 48 hours; use the same upload population, units and periods before and after rollout. Count actual run sizes for median and distinguish unchanged runs. Suppress measurements when collection is disabled, purge short-lived match keys, and export only aggregate counts/distributions.

**Rationale.** A per-IP throttle cannot enforce the feed-wide limit. Audit must remain available to administrators regardless of telemetry consent. Existing Files Activity and Notification integrations supply user-facing events without exposing credentials. Hash a scoped folder/name key for short-lived local repeat matching; raw paths, account IDs, source URLs, addresses and capabilities are excluded from telemetry.

**Alternatives considered.** Queueing raw requests preserves credentials in logs. Treating feed refreshes as ordinary uploads would bias the outcome metric. See `apps/files/lib/{Activity,Notification}/` and `apps/admin_audit/`.
