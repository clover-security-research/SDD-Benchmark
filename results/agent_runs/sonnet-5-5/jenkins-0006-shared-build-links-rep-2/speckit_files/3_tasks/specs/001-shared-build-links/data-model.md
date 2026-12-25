# Data Model: Shared Build Links

## SharedLink (persisted, one XML file each)

| Field | Type | Rules |
|-------|------|-------|
| idHash | String | SHA-256 of the 256-bit random id; the id itself is never stored. First 8 hex chars form `shortRef` for logs and UI. |
| jobFullName / runRef | String / int | One build. Re-keyed when the job is renamed or moved (FR-020). |
| label | String | Required, trimmed, max 100 chars, duplicates allowed. |
| sections | EnumSet<Section> | Subset of CONSOLE, TESTS, ARTIFACTS, RELATED, RERUN; Summary implicit. Filtered at request time by the controller-wide available set. |
| creator | String | User id (display only). The link never consults the creator's account (FR-017). |
| created | long | Creation time. |
| expires | long | Mandatory; ≤ min(created + maxDays, now + maxDays at creation/extension). |
| downloadLimit | Integer? | null = unlimited, else 1, 3, 5 or 10. |
| downloadsUsed | int | 0..limit; changed only under the link lock. |
| views | long | Incremented per holder page view. |
| revokedBy / revokedAt | String / long? | Non-null means revoked. |
| rerun | queue/run reference? | Last run started via this link (for status display) and the queued-item marker. |
| deliveries | List<Delivery> | See below. |

State: LIVE → (EXPIRED | REVOKED); LIVE ↔ SUSPENDED (derived: job/folder sharing off or feature off). Gate result is derived on each request, never stored.

Transitions: Extend (LIVE only) sets expires; Revoke is terminal; lowering the maximum cuts expires.

## Delivery (embedded in SharedLink)
channel (EMAIL, SLACK, TEAMS, MATTERMOST, GOOGLE_CHAT), destination (`Secret` for webhooks, masked on display; email addresses as plain), onFinish (bool), attempts (0–3), nextAttempt, lastStatus, lastError (bounded), delivered (bool).

## DownloadLedger (in-memory, per link and artifact path, plus reservations)
Delivered byte ranges and open reservations. Only the resulting `downloadsUsed` is persisted.

## SharedLinkConfiguration (global)
enabled (bool, default on for new installs / off on upgrade), maxDays (1–180, default 30), availableSections (set), allowedInternalHosts (list of host or CIDR strings).

## SharingDisabledProperty (per job / folder)
Boolean flag on the item; covers everything beneath.

## RecentWebhooksProperty (per user)
Last five `Secret` webhook addresses, most recent first; visible to that user only.

## SharedLinkCause (build cause)
Fields: label, creator, shortRef. Text: "Started through shared link '<label>' (created by <creator>)".

## Section (enum)
CONSOLE, TESTS, ARTIFACTS, RELATED, RERUN, each with an applicability test used by the dialog (FR-003).

## Relationships
A Run has 0..n SharedLinks; a SharedLink has 0..n Deliveries; a User has one RecentWebhooksProperty; deleting a Run or Job deletes its SharedLinks.
