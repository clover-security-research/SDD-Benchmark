<!-- SPDX-FileCopyrightText: 2026 Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later -->
# Phase 0 research

## Integration and permissions

**Decision** — Extend the bundled Files app. Use its AppFramework routes, application registration, migrations, admin settings and existing Vue entry points. Resolve IDs through the acting user's folder and evaluate effective CREATE (Upload), account status and access rules. Check the backing mount through share wrappers, including Team folders identified by their provider. Require a supported ordinary home destination for feeds.

**Rationale** — A recipient's path and owner can differ. Membership may survive a share deletion through another grant. Recompute on share, group, account and mount changes. Where permission changes lack a public event, add a narrowly scoped post-change event at the mutation service and test its consumers. Reconcile periodically as a fallback.

**Alternatives considered** — Path keys break on moves. Checking share rows or the UI alone misses effective grants and background operations.

## Network and accounting

**Decision** — Build one Files transport around IClientService. Follow lib/private/Http/Client/Client.php for proxy configuration and request options. Disable automatic redirects, cookies and decompression. Rebuild each hop with fresh policy checks. Restrict accepted bodies to identity encoding. Use HEAD for optional metadata and inspect GET headers before body delivery. Bound time, headers and temporary disk use.

**Rationale** — A HEAD result can be absent or stale. Use a bounded streaming reader with transactionally reserved byte allowances before reads. Verify the selected handler actually supports bounded reads and destination binding. Extend the shared client with opt-in options if needed, preserving other callers' defaults. Require equivalent destination enforcement at a resolving proxy or refuse the request.

**Alternatives considered** — Global local-address permission widens unrelated access. Buffered downloads and after-the-fact counters cannot enforce concurrent ceilings.

## Publication and recovery

**Decision** — Follow apps/dav/lib/Connector/Sabre/File.php put staging and hook semantics. Factor shared finalization into the filesystem layer where necessary. Use a completed private stream and a backend atomic commit with identity checks. Test local, object, Team and external storage separately. Support one-time creation on all eligible mounts through native safe creation or staged promotion. Fail with a storage error if the backend cannot guarantee safe delivery.

**Rationale** — Plain putContent and DAV's direct-write fallback can expose incomplete data. A rename followed by a separate overwrite can leave an incorrect name. Require a guarded combined operation for changed names, with rollback on failure. Verify cache identity, share continuity and version behavior before rollout.

**Alternatives considered** — Delete and recreate loses references. Holding a filesystem lock during download blocks ordinary edits.

## Execution and measurement

**Decision** — Use persisted FIFO runs, queued jobs carrying IDs and a time-sensitive timed dispatcher. Use the instance timezone (UTC fallback), binary size units and local calendar days. Anchor hourly schedules to creation minute. Treat interval restrictions as schedule-only. Use a rolling minute for triggers. Measure repeat uploads locally using a rotating keyed folder/name digest with 48-hour expiry and overlapping keys across rotation.

**Rationale** — Cron retries must survive worker loss. Calendar slots handle DST and aggregates can leave the instance without identifying data. No survey app is bundled here. Provide an aggregate provider to an explicitly opted-in reporting consumer and disable collection by default.

**Alternatives considered** — Browser timers require an open session. Fixed-minute buckets allow bursts. Exporting file events would disclose user data.
