<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Service Accounts Data Model

Names are conceptual. Use portable schema migrations, UTC timestamps, unique keys and indexed ownership and due-time queries. Store public identifiers separately from secrets.

| Entity | Fields and relationships | Validation and lifetime |
|---|---|---|
| Service account | Existing UID, description, enabled state, origin (new or converted), creation/conversion time, authorization generation | Unique local UID. Display name stays in the existing account model. The service marker persists when disabled. Delete metadata and dependents through the normal account deletion lifecycle. |
| Policy | Feature/delivery switches, max lifetime, eligible manager groups, delegated admin permission, approved receiver records | Both switches default on. Lifetime 7–365 days, default 90. Manager groups default to all eligible personal users. Instance admin writes. |
| Manager assignment | Service UID plus subject kind and user UID or group ID, assigned by and at | Unique subject per account. At least one eligible individual on create or explicit reassignment. Resolve effective groups at use time. Remove deleted subjects and notify administrators if the last effective manager is lost. |
| Credential | Stable ID linked to native token ID and account UID, label, issuer, scope snapshot, capability flags, source, device label, requested lifetime, issue/expiry times, last-use time/IP, generation, reminder marker | Validity is active generation, unexpired token, enabled account and enabled feature. Renewable until revoked under current policy. One secret exposed on issuance; only native verifier retained for active credentials. |
| Pairing | One row per service UID, generation, keyed code verifier, expiry, device limit, success and wrong-attempt counters, terminal reason | Six ASCII digits, including leading zeroes. Seven days. Capacity 1–50, default one. Fifth wrong attempt exhausts the current code. Replacing the row advances generation and invalidates prior codes. |
| Destination and approval | One destination per account with URL, approval reference and generation. Instance approval records hold canonical endpoint and permitted addresses. | Approval checked on every send. Destination change, approval withdrawal and affected credential/account teardown cancel pending work. |
| Rotation and attempts | Credential and destination generation, rotation ID, encrypted staged material, issuance/expiry, lease, retry deadline, attempt timestamps, sanitized receiver, status/error, duration, excerpt | Unique pending rotation per credential generation. Excerpt at most 4 KiB after sanitization. Store no live credential in job arguments, attempt history or event payloads. Delete staged material on terminal transition. |
| Scan policy and profile | Account enablement and group restrictions, private badge lookup keyed to recipient, owned folder ID preference | Badge ambiguity denies selection. Choose a new valid folder when an explicit choice is missing. Create default /Scans on first successful delivery if no folder preference exists. |
| Challenge and recipient session | Opaque verifier, recipient UID, account UID, device credential and generation, timestamps and state | One-time browser confirmation for the intended eligible recipient, followed by device-bound authorization for at most five minutes. End on exit, expiry or loss of eligibility. |
| Scan provenance | Recipient UID, source account UID, storage/file identity, containing folder ID, delivered time | Store metadata only. Device visibility requires file still present in the current folder, matching provenance and current authorization. Sort by modification time then file ID. |
| Usage aggregates | Time bucket, approved metric dimension, count or histogram bucket | No user, network, device or file identifiers in exports. Capture distinct account/credential transitions once. |

## State Transitions

- Account conversion commits the service marker, manager records, conversion metadata, eligible app-password mappings and interactive credential invalidation together. Keep existing UID, files, shares and groups. Legacy expiry is the earlier existing expiry or conversion time plus policy maximum. Sweep session state and enforce the marker even if legacy browser state survives cleanup.
- Renewal keeps the secret and sets expiry to now plus the lesser of the original lifetime and current cap. Self-rotation replaces the verifier, preserves scope and capability and starts a new capped lifetime. Both reschedule reminders and cancel conflicting pending replacements. Scheduled due time remains 30 days from issuance or rotation.
- Pairing consumes a successful slot with credential insertion or commits neither. Count wrong attempts atomically. Emit exhaustion once on its state transition. Replaced, expired and exhausted generations cannot issue.
- Scheduled replacement proceeds from due to pending to acknowledged, failed or cancelled. A live generation must still match to acknowledge. Preserve the old expiry during pending delivery, including when it falls inside the retry window. Acknowledgment swaps active verifier and fences stale workers. Retry for at most 24 hours. Disablement invalidates access and cancels pending work. Re-enable requires fresh issuance for credentials invalidated by account disablement.
- Upload authorizes recipient, device, folder and account before writing. Use exclusive creation with a suffix on collision. Keep incomplete uploads out of device results and reconcile files without committed provenance after a write failure.
