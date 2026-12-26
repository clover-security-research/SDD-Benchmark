<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Service account data model

Proposed core tables use the configured prefix, UTC instants, stable opaque external IDs and indexed foreign identifiers. Keep existing user, group, share, token and file records authoritative. Use transactional cleanup for dependent rows.

| Record | Fields and invariants |
| --- | --- |
| Core app config | enabled and delivery enabled default true, eligibility all or group IDs, integer max days 7–365 default 90 |
| sa_accounts | unique local UID, required description, created time, new/converted, enabled, version, orphan flag, scan enabled false, audience all or selected group IDs, destination URL, registering actor and destination revision. Require unique normalized login and nonblank display name on user record |
| sa_managers | unique account, principal type and UID/GID, reverse principal index. Require at least one eligible named human on creation, conversion and assignment edits |
| sa_tokens | stable ID, account, name, creator, issued time, manual/paired/migrated, device and invitation ID, unique active provider ID, assigned days, expiry, last rotation, next due time, last human review and review due, reminder markers, usage state/time/IP, version. Scope lives on provider row |
| sa_codes | ID, account, keyed digest of zero-padded six digits, created, expires after seven days, capacity 1–50 default 1, used, errors, first success, terminal reason. Account points to latest ID |
| sa_deliveries | unique token ID, delivery ID, unique candidate provider ID, encrypted payload, destination revision, started, candidate expiry, attempt count, next attempt, lease, state. Index due time and lease |
| sa_attempts | account/time index, delivery or test ID, sanitized destination, status or failure category, milliseconds, masked response prefix up to 4096 bytes |
| sa_recipients | unique person UID, private badge string preserving leading zeros with nonunique lookup index, nullable folder ID. Null selects default |
| sa_metrics | daily counters by event and origin, anonymous first-pair latency samples. No names, addresses or secrets |

## Transitions

- Resolve enabled human assignments and group members under current eligibility on every request. Notify newly effective managers. Remove deleted principals and alert instance and delegated admins once per transition to zero effective managers. Allow administrative repair.
- Lock the local identity for conversion and coordinate concurrent login and issuance. Validate manager and local source first. In one transaction preserve UID and all permitted permanent app passwords, map existing scopes, names and usage, mark missing history or creator unknown, cap expiry at earlier deadline or now plus maximum. Clear embedded passwords, remove login password, invalidate temporary sessions and pending flows. Roll back fully on failure and invalidate caches on commit. New unused tokens have explicit never-used state.
- Compare account version and latest code inside the transaction. Reject disabled, superseded, expired or terminal invitations before comparison. Commit wrong attempts even on rejection. Fifth mistake or final slot closes and emits one exhaustion event. Correct requests insert provider and inventory rows with slot increment atomically, recording first success once. Retry conflicts from fresh state. Never reset mistakes on success.
- Issue for 1 through current maximum days. Renewal including after expiry and rotations start from now with min(assigned days, current maximum). Renewal retains secret. Expiry denies authentication. Notify current managers in-app and by mail once per deadline at seven days remaining or immediately if shorter. Review due one assigned lifetime from issue or human review, with independent reminder, acknowledgement and overdue flag. Renewal counts as review. Rotation does not.
- At issue or rotation plus 30 days, claim active configured tokens once. Stage a passwordless candidate with identical grants and device attribution, usable during handoff under the same account checks. Retry the same encrypted replacement after 1, 2, 4, 8, 16, 32 then 60 minutes capped hourly until 24 hours. Revalidate lease, account, switches, destination and token generation before each send and on completion. Cancel stale work and erase candidate and payload on lifecycle or destination change, renewal or self-rotation. On 2xx promote candidate and invalidate predecessor atomically. Original expiry always applies. At timeout discard candidate, alert managers and require explicit manager recovery. Disablement blocks both credentials and pairing immediately. Revocation removes inventory and both provider rows. Deletion purges all dependent account records including history and uses normal user file deletion.
- Resolve exactly one local human by selector. Recheck audience and current folder containment, file permissions and scope for each operation. Create /Scans only on first default upload. Reserve a unique suffixed filename atomically. Never fall back from a missing chosen folder. Recipient Activity records service actor, filename and destination.

## Reporting

Emit account and manager Activity for all FR-024 events. Audit FR-025 successes and failures with actor (anonymous installer where applicable), UTC time, account and outcome. Exclude secrets from events, exceptions and logs. Report live account totals and new/converted fractions, per-account paired/manual/migrated counts, median first-success delay, acknowledged non-test attempts divided by non-test attempts, automatic successes divided by all completed rotations, and UTC daily successful uploads and reprints. Show unavailable for empty denominators.
