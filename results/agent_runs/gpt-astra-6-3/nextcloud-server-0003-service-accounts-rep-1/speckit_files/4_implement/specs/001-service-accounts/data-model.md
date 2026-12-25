<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Service account data model

Use portable core migrations with short table names, UTC timestamps and unique constraints below. Existing users have no service row. Missing policy config on installation or upgrade resolves to enabled, delivery enabled, maximum 90 days and everyone eligible. Validate booleans, integer 7–365 and existing group IDs. Selected groups with no members grant nobody access.

| Record | Fields and invariants |
|---|---|
| Service | Unique canonical local UID, description, created time, new/converted origin, revision, scan enabled and audience mode, destination URL, editor, changed time and destination revision. Reuse user display name, enabled flag, quota and memberships. |
| Assignment | Unique UID, kind (person/group), principal ID. Separate audience group links. Require a named eligible enabled human on create, conversion and assignment edits. Resolve live eligibility intersected with direct or group assignment. |
| Credential | Stable ID, UID, unique active provider ID, generation, name, scope blob reference, read-only ceiling, creator, origin (manual/converted/paired), device, issued time, lifetime days, expiry, review deadline, last rotation, last use/IP and usage provenance (never/known/unknown). Index UID and deadlines. |
| Invitation | One current row per UID, generation, keyed code verifier, creation, expiry at seven days, capacity 1–50, successes, failures, first success and terminal reason. Preserve leading zeros. |
| Delivery | Unique open work per credential, expected generation and destination revision, candidate provider ID, encrypted retry payload, proposed expiry, due, first attempt, next attempt, lease and state. Index state and next attempt. |
| Attempt | Delivery ID, account UID, timestamp, destination, HTTP status or transport error, elapsed milliseconds and sanitized response prefix. Samples have no credential. |
| Recipient | Existing local person, private editable badge string with nonunique exact lookup, optional Files node ID preference. Distinguish unset from missing node. No separate document store. |

## State transitions

- Remove deleted principals. Recompute on membership, policy and user changes and reconcile periodically. Notify newly effective managers by account name and both admin roles on transition to zero. Keep orphaned accounts assignable. Management never implies group administration.
- Conversion preserves valid permanent app password hashes and restrictions, clears password material including provider password copies, removes interactive tokens and starts review now plus policy lifetime. Cap expiry at the earlier existing deadline. Mark missing historical usage unknown.
- Require live account, enabled feature, current provider binding and both deadlines strictly in the future. Positive lifetimes default to policy maximum. Human renewal resets both deadlines from now using the stored lifetime capped by current policy. Rotation resets expiry only and increments generation. Warn once per deadline in app and email seven days ahead or immediately when closer. Link to an authenticated renewal action. Retain suspended inventory for human renewal.
- Replace invitations atomically. Compare generation, revision, time and counters on commit, retry conflicts against the same generation. Commit wrong guesses even on denial. Exhaust once at capacity or five failures and notify once. Roll back the place if token creation fails.
- Queue at issue or last rotation plus 30 days. Claim due work once. Recheck live policy, binding and destination before each send and on acceptance. On 2xx switch provider binding atomically and invalidate old caches. On failure retry after 1, 2, 4, 8 minutes and so on capped at one hour until 24 hours from first attempt. Then destroy candidate, alert and require explicit recovery before another cycle. Cancel stale candidates on renewal, rotation, revocation, disablement or destination change. Already transmitted requests cannot be recalled.
- Revocation removes all provider versions and inventory. Deletion cascades through assignments, audience, invitations, credentials, delivery and attempts by UID and invokes normal user deletion. Retain independent administrative audit without secrets.

## Event projections

Record actor, UTC time, UID and outcome for FR-26 operations, including rejected pairing. Route FR-25 events to account and effective managers. Credit the copier in recipient Activity with file and folder. Exclude credentials, codes and badges from events.

Use aggregate daily counters and de-identified first-pair intervals. Report current account origin counts and fractions, per-account token origin counts and paired fraction, median elapsed time to first success, accepted real attempts / real attempts, automatic completions / all rotations and daily scan and reprint successes. Return null for empty denominators.
