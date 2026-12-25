# Data Model: Email-In Channel Posting

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

Entities come from the spec's Key Entities section. Field names are proposals for the implementation; they follow the conventions of the existing email models (`ChannelEmailAddress` in `zerver/models/streams.py`, `MissedMessageEmailAddress` in `zerver/models/scheduled_jobs.py`). Migrations follow `docs/subsystems/schema-migrations.md`.

## Entity: Channel inbound address (new)

Model: `ChannelInboundEmailAddress` (proposed), beside `ChannelEmailAddress` in `zerver/models/streams.py`. This is distinct from the existing per-sender token (plan D-1).

| Field | Type | Notes |
|---|---|---|
| `realm` | FK `Realm` | Denormalized for realm-scoped lookups, as `ChannelEmailAddress` does |
| `channel` | FK `Stream` | One current address per channel |
| `email_token` | CharField(32), unique, indexed | Generated like `generate_email_token_for_stream`; the routing key |
| `email_posting_enabled` | Boolean, default `False` | FR-003, FR-039 |
| `date_created` | DateTime | |
| `date_replaced` | DateTime, nullable | Set when replaced; the old token row is kept with `replaced` = True |
| `replaced` | Boolean, default `False` | Replaced tokens route nothing (FR-004) |

**Constraints**:
- At most one row per channel with `replaced = False` (partial unique index, or a unique constraint on `(channel, replaced)` with care for `replaced = True` rows; implementation choice recorded in tasks.md).
- Replaced rows are retained so that mail to an old address gets a deliberate refusal rather than "address not valid" (spec Edge Cases, US5 scenario 4). Retention of replaced rows is bounded by the same cleanup as `InboundEmailEvent`.

**State transitions**:

```text
active (replaced=False, enabled=True)  --disable-->  active (replaced=False, enabled=False)
active                                 --enable--->  active
active                                 --replace-->  replaced (replaced=True) + new active row
channel archived/deleted               -->           mail refused; row is cascaded or ignored
```

**Validation rules**:
- Only channel administrators may change `email_posting_enabled` or replace the token (FR-003, FR-004; SC-007).
- Address visible only to channel members (private) or users who can see the channel (public) (FR-002).

## Entity: Inbound email event (new)

Model: `InboundEmailEvent` (proposed), `zerver/models/`. One row per inbound email, per target (FR-016, FR-037).

| Field | Type | Notes |
|---|---|---|
| `realm` | FK `Realm`, nullable | Set when the target resolves to a realm |
| `sender_address` | EmailField | As in `From`, normalized to lowercase for lookups |
| `sender_authenticated` | Boolean | Result of D-2 |
| `user_profile` | FK `UserProfile`, nullable | Resolved sender (FR-037) |
| `channel` | FK `Stream`, nullable | Target channel (FR-037) |
| `target_address_kind` | CharField choice | `channel`, `reply`, `catch_all`, `unknown` |
| `outcome` | CharField choice | `posted`, `bounced`, `not_posted_no_bounce` (FR-016 classes; refinement below) |
| `reason` | TextField, nullable | Short machine-readable reason, for example `auth_failed`, `no_account`, `multiple_accounts`, `channel_disabled`, `rate_limited`, `multi_recipient` |
| `message_id_header` | CharField, indexed | From the email `Message-ID`; duplicate suppression (FR-015) |
| `date_received` | DateTime | Indexed for cleanup |
| `raw_mail` | BinaryField, nullable | Retained 7 days; cleared by cleanup (FR-038) |

**Outcome classes (FR-016)**: `posted`; `bounced` (authenticated sender, bounce sent); `not_posted_no_bounce` (unauthenticated, automated notice, or bounce itself: FR-030). Every row has exactly one outcome.

**Access**: Realm administrators only (FR-038). `raw_mail` is never exposed through the API in this feature.

**Retention**: A daily cleanup job deletes events older than 7 days (raw mail and the row, or clears `raw_mail` and keeps the row for the audit record). Which of these to do is a decision for review: the audit record (FR-037, SC-006) and the raw-mail retention (FR-038) have different periods in the spec, so the plan keeps the row and clears `raw_mail` after 7 days. **Open question**: the spec does not say how long the audit record itself is kept. Default in this plan: same 7 days, to be confirmed.

**Duplicate suppression**: a `message_id_header` already seen within the retention window for the same realm produces no post (FR-015). Implementation: index on `(realm, message_id_header)`; lookup before posting.

## Entity: Reply address (reused)

Model: `MissedMessageEmailAddress` (existing, `zerver/models/scheduled_jobs.py`). No schema change.

| Field | Notes |
|---|---|
| `message` | FK `Message`; the referenced channel message |
| `user_profile` | FK `UserProfile`; the user the reply address was issued to (FR-018) |
| `email_token` | Unique token; routing key |
| `timestamp`, `times_used` | Existing |

**Validity** (FR-019): valid while `message` exists and `user_profile` can access the channel. No expiry field is added.

**Change in this feature** (plan D-3): when email posting is enabled, a reply is accepted only if the authenticated `From` account is `user_profile`.

## Entity: Bounce notice (not persisted)

Generated per refusal and sent with `send_email` (plan D-9). Attributes: reason, quoted original content (the sender's own message only, FR-031), resolved target (channel name only if the sender can access it, FR-029). Recorded via `InboundEmailEvent` with `outcome = bounced`.

## Entity: Catch-all channel setting (new realm setting)

Stored on `Realm` as a nullable FK to `Stream` (for example `email_catch_all_channel`), default to the channel named `#email` when set up by the admin flow (FR-033). A missing or deleted channel means no catch-all (FR-034; the FK uses `on_delete=SET_NULL`).

**Note**: The default `#email` is applied by the admin-facing configuration, not by the database default, so that the migration does not have to create a channel.

## Entity: Approved internal image host (server setting)

Not a database entity in this plan. A server setting list, `EMAIL_POSTING_REMOTE_IMAGE_HOSTS` (plan D-6). Hostnames only. Edits require a server restart. This is a deliberate decision: the spec leaves ownership with an administrator, and a server setting keeps it out of the realm admin UI. Revisit if realm-level control is needed.

## Entity: Audit record

Same as `InboundEmailEvent`. The spec's "audit record" is this table; it is not `RealmAuditLog` (plan D-7).

## Relationships

```text
Realm 1—* ChannelInboundEmailAddress *—1 Stream (channel)
Realm 1—* InboundEmailEvent
InboundEmailEvent *—0..1 UserProfile
InboundEmailEvent *—0..1 Stream
Message 1—* MissedMessageEmailAddress *—1 UserProfile   (existing)
Realm 0..1—1 Stream (catch-all)
```

## Migrations (summary)

1. Create `ChannelInboundEmailAddress`, with indexes and constraints.
2. Create `InboundEmailEvent`, with indexes on `(realm, message_id_header)` and `date_received`.
3. Add `Realm.email_catch_all_channel` (nullable FK).

All additive. Rollback = drop tables and columns; no existing data is rewritten. Migrations need review before merge (see plan "Items for human review").
