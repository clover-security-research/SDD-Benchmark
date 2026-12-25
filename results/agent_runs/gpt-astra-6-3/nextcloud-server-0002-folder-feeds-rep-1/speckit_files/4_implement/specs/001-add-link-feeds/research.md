<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Research and design decisions

All choices below apply to Nextcloud 36. No clarification remains open.

## Integration and authority

**Decision** Extend Files using the attribute-based OCS pattern in `apps/files/lib/Controller/ConversionApiController.php`. Resolve all matching nodes in each user's mounted tree, check effective CREATE on the folder and normal permissions for the intended node operation. Distinguish shared wrappers from their underlying Team or external mount via mount provider metadata. Fail closed for unknown feed storage.

**Rationale** Multiple grants can survive a single revocation. Member actions and creator execution require independent checks. Use share, group, account and node listeners plus periodic reconciliation for indirect changes. Confirm actual deletion separately from unmounting.

**Alternatives considered** A stored path breaks on moves. A single share record misses custom permissions. Owner impersonation bypasses ordinary write rules.

## Retrieval

**Decision** Use a dedicated adapter over IClientService. Inspect `lib/private/Http/Client/Client.php` for proxy, redirect and sink handling. Disable automatic redirects, cookies, content decoding and connection reuse. Canonicalize HTTP(S) authorities, reject userinfo, resolve A/AAAA including mapped addresses, reject ambiguous mixed results and bind a verified address per connection with cURL resolution while retaining hostname verification. Permit private network addresses only for matching DNS names, never loopback, link-local, reserved or metadata destinations. Apply any necessary local exception only to that validated request. Honor proxy exclusions and require equivalent enforcement at a resolving proxy or refuse the transfer.

**Rationale** A preliminary DNS lookup cannot establish the destination used later. Repeat checks on HEAD and GET and each relative or absolute redirect, stopping before hop six. Probe with bounded HEAD on input, defer size/name metadata to GET if HEAD unsupported and require a name when no fallback exists. Strip authorization on origin changes. Restrict saved credential reuse to authorized runs and same-origin edits.

**Alternatives considered** Global local-access settings affect other clients. Buffered responses cannot enforce unknown lengths. Use header checks and an identity-encoded bounded sink with incremental SHA-256 and private temporary storage.

## Publication and limits

**Decision** Follow the locked part-file finalization pattern in `apps/dav/lib/Connector/Sabre/File.php`. Reuse or extract its hook-aware storage operations, verify length, quota, etag and identity under lock, and retain rollback material until content and rename both succeed. Require safe finalization or fail before modifying the target. Test on local and supported remote storage.

**Rationale** Plain putContent has no general atomicity guarantee. Delete and recreate breaks references. A database transaction alone cannot undo storage changes. Journal publication intent and reconcile interrupted commits before retrying or deleting staging.

**Alternatives considered** Per-process counters race across workers. Reserve allowance through conditional database updates, settle actual bytes and reclaim unused reservations after verified worker termination.

## Scheduling, reporting and measurement

**Decision** Register a minute TimedJob in Files appinfo and enqueue QueuedJob work by ID, with a durable pending scan for missed enqueue operations. Use instance timezone (UTC fallback), first occurrence at a repeated wall time and first valid minute after a clock gap. Coalesce missed ticks. Use CriticalActionPerformedEvent consumed by `apps/admin_audit/lib/Listener/CriticalActionPerformedEventListener.php`, Files Activity and Notification providers.

**Rationale** Separate workers let immediate runs start without waiting for recurrence. Persist sanitized outcomes independently of optional consumers. No survey client is bundled here. Provide an explicitly opted-in aggregate provider for installation reporting with no new outbound collector.

**Alternatives considered** Browser timers stop on navigation. Raw upload histories disclose filenames. Use short-lived keyed folder/name fingerprints only while opted in, counting completed user uploads over 50 MB with a prior matching large upload within 48 hours. Use decimal MB/GB throughout.
