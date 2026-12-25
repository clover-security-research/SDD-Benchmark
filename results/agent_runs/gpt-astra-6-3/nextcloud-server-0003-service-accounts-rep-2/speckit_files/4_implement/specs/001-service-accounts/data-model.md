<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->
# Phase 1 data model

Logical records below use core migrations, portable query builder types, UTC epoch seconds and opaque IDs. Use UID and GID lengths and case rules from the corresponding backends. Use unique indexes for identities and explicit cleanup for external user/group references.

| Record | Fields and invariants |
| --- | --- |
| Policy | Singleton versioned config, enabled and delivery enabled default true even on upgrade, eligible GIDs empty means everyone, maxDays integer 7–365 default 90. Validate entire update before save. |
| Account | Local UID primary key, description, new/converted origin, createdAt, revision, disabledAt, reviewDue, destination URL, setter, destination version, scanEnabled default false, allowed scan GIDs empty means everyone. Display name, enabled flag, files and groups remain native. |
| Assignment | Unique (UID, user/group kind, principal ID), reverse principal index. Require an eligible named human on assignment. Effective managers are enabled people in direct or expanded assignments intersected with policy. |
| Credential | Stable ID, UID index, unique active provider ID, generation, name, origin manual/converted/paired, creator, createdAt, lifetime seconds, expiresAt, rotatedAt, nextRotation, reminder deadline sent, device, code ID, lastUse, lastIP and historical completeness flag. Provider holds canonical grants. Null usage with incomplete history means unknown. |
| Invitation | ID, UID, keyed code digest, createdAt, expiresAt (+7 days), capacity 1–50, used, failures, firstSuccessAt, closedReason. Account stores sole current ID. Keep counts after closure, erase verifier. |
| Pending delivery | Unique credential ID, generation, destination version, inactive provider ID, ciphertext, proposed expiry, firstAttempt, nextAttempt, attempt count, lease ID and leaseUntil. Index due times for workers. |
| Attempt | ID, UID/time index, test or rotation, credential ID if applicable, destination without sensitive components, status or normalized failure, elapsed ms, sanitized response prefix ≤4096 bytes. |
| Recipient | UID key, optional private badge string indexed by keyed normalized lookup (preserve leading zeros), optional selected folder ID. Resolve exactly one enabled local human. Store no scan copies. |
| Event and totals | Unique event ID, actor, subject UID, type, timestamp, safe metadata, dispatch state. Daily counters by event/origin and first-pair delay samples without file contents. |

## State and transaction boundaries

- Lock by conditional account revision increment first, then invitation or credential generation. Retry conflicts with fresh policy, actor and clock. In one commit close prior code on replacement, or increment failures on mismatch, or allocate and issue on match. Persist failures before returning denial. Close once at five failures, capacity or expiry. Reject at now ≥ deadline. Notify on exhaustion.
- Conversion locks the local identity before inventory, excludes temporary sessions and keeps original scopes and IDs. Set expiry to min(existing deadline if present, now + maximum), lifetime to remaining validity for usable clients. Never revive invalid tokens. Commit marker, assignments, inventory and session invalidation together. Evict caches after commit.
- Active → expired → renewed retains the verifier. Renewal uses now + min(saved lifetime, current cap). Revocation removes all provider versions and pending data. Rotation increments generation, preserves inventory and starts a capped lifetime. Schedule at issue or last rotation +30 days, using conversion as baseline when unknown. Renewal leaves this schedule intact.
- Claim pending work transactionally, release before network I/O. Revalidate policy, account, generation and destination before sending and on completion. On 2xx atomically swap provider pointer and retire old material. Proposed expiry starts at preparation and is transmitted unchanged on retries. Treat preparation as the rotation timestamp for lifetime and scheduling once acknowledged. On failure keep original deadline. At 24h erase pending material, alert once and mark cycle failed until explicit intervention or next 30-day cycle. Never authenticate an expired predecessor during retries.
- Destination replacement, self-rotation, revocation or disablement invalidates pending work and leases. Feature suspension blocks access and cancels sends while retaining inventory. Account deletion uses native user deletion and purges dependent records including history. Retain only required independent audit and aggregate evidence. Reconcile owner loss on deletion, disablement, conversion, group and policy changes. Alert administrators on transition to zero effective managers.
