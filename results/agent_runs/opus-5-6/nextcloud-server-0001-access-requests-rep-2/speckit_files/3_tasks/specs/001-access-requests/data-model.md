# Data Model: Access Requests

**Feature**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

Four new tables, created by one migration in `apps/files_sharing`. Timestamps are Unix seconds. Booleans are avoided for Oracle compatibility. `oc_share` is unchanged.

## `files_sharing_requests` – Access request

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint, PK | no | |
| `reference` | string 16 | no | Unique. Support reference; grants nothing |
| `file_id` | bigint | no | As submitted; may not exist |
| `requester_type` | smallint | no | 1 local, 2 email, 3 federated |
| `requester_id` | string 255 | no | User ID, lower-cased email or Cloud ID |
| `display_name` | string 128 | yes | External only, as typed |
| `remote_name` | string 128 | yes | From the remote server; shown as unverified |
| `avatar` | string 64 | yes | File name in app data |
| `level` | smallint | no | 1 View, 2 Edit, 3 Edit & share |
| `message` | text | yes | At most 1,000 characters |
| `stage` | smallint | no | 0 received, 1 open, 2 undeliverable, 3 suppressed |
| `state` | smallint | no | 0 pending, 1 deciding, 2 approved, 3 declined, 4 withdrawn, 5 expired |
| `closed_reason` | string 32 | yes | For example `replaced` |
| `active_key` | string 64 | yes | Unique. Set while an `open` request is pending |
| `created_at` | bigint | no | |
| `expires_at` | bigint | no | From the setting at creation |
| `processing_since` | bigint | yes | Claim of the processor (R3) |
| `deciding_since` | bigint | yes | Claim of a decision (R9) |
| `closed_at` | bigint | yes | |
| `decided_by` | string 64 | yes | Actual decider, or the rule's creator |
| `decision_method` | smallint | yes | 1 Nextcloud, 2 email, 3 rule |
| `rule_id` | bigint | yes | Kept after the rule is deleted |
| `granted_level` | smallint | yes | |
| `share_id` | string 64 | yes | Full share ID |
| `decline_note` | text | yes | At most 1,000 characters |
| `confirmation_sent_at` | bigint | yes | For the 5-per-day limit |

**Indexes**: unique `reference`; unique `active_key`; (`file_id`, `state`); (`requester_type`, `requester_id`, `file_id`); (`state`, `expires_at`); (`closed_at`); (`requester_id`, `confirmation_sent_at`).

`active_key` = SHA-256 of requester type, requester ID and file ID. It is null for every row that is not open and pending, which unique indexes permit on all supported databases.

### Validation

- `level` 3 is refused for email requesters.
- External: name of 1–128 characters after cleaning; valid address (`IEmailValidator`) or valid Cloud ID (`ICloudIdManager`) on another server.
- Signed-in: identity always comes from the session; name and identifier in the body are refused.
- Signed-in with existing access: the level must add at least one permission.

### State

```text
             ┌─ share failed ─┐
             ▼                │
 pending ─► deciding ─────────┴─► approved
    │
    ├─► declined
    ├─► withdrawn   (by the requester, or closed_reason = replaced)
    └─► expired
```

- Every change is a conditional update on the current state; if no row changed, someone else was first.
- Only `open` rows can be decided. `undeliverable` and `suppressed` rows can only be withdrawn or expire.
- `deciding` is reported as pending everywhere.
- Closing clears `active_key` and dismisses deciders' notifications.
- Decision tokens stay stored after closing so the link can say who answered. They cannot decide any more.

### Stage

`received` is set on insert. `RequestProcessor` then does the following, in order:

1. Send the confirmation email, within limits, and look up the remote profile.
2. Mark as `suppressed` if the requester already has an open pending request, or was declined less than 24 hours ago.
3. Mark as `undeliverable` if the item is missing, trashed, unsupported or owned by the requester.
4. Otherwise set `active_key` and `open`. Losing the unique-key race means `suppressed`.
5. Approve through a matching rule, or notify the deciders.

For signed-in requesters the cooldown and replacement are handled at submission, because only their own requests are involved. Replacing closes the old row as `withdrawn` / `replaced`.

## `files_sharing_req_tokens` – Status and decision links

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint, PK | no | |
| `request_id` | bigint | no | Indexed |
| `kind` | smallint | no | 1 status, 2 decision |
| `user_id` | string 64 | yes | Decider; set only for kind 2 |
| `token_hash` | string 64 | no | Unique. SHA-256 |
| `created_at` | bigint | no | |

A decision token is usable if its request is `open` and pending **and** its user is still a decider at that moment.

## `files_sharing_req_rules` – Auto-approve rule

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint, PK | no | |
| `folder_id` | bigint | no | Indexed |
| `created_by` | string 64 | no | Indexed |
| `kind` | smallint | no | 1 group, 2 email domain |
| `value` | string 255 | no | Group ID, or lower-case ASCII domain |
| `created_at` | bigint | no | |

Unique (`folder_id`, `kind`, `value`, `created_by`).

**A rule matches when all of these hold at that moment**: the setting is on; the level is View; the folder is the item or one of its parents in the owner's files; the creator is a decider on the *item* and may share it with this requester; and either

- group: creator and requester (a local user) are both current members, or
- domain: the requester's address has exactly this domain.

Matching rules are tried by ascending ID. If the share cannot be created, the request goes to the deciders.

## `files_sharing_req_stats` – Daily totals

| Column | Type | Notes |
|---|---|---|
| `day` | string 10 | Part of PK |
| `metric` | string 64 | Part of PK, for example `link_not_found`, `requests_email` |
| `count` | bigint | |

No user, item or address is stored.

## Not stored

- **Decider**: always worked out from current permissions (R5).
- **Resulting share**: an ordinary row in `oc_share`, with the owner as sharer.
- **Pictures**: PNG files in `files_sharing` app data, removed with their request.

## Retention

| Trigger | Effect |
|---|---|
| Hourly job | Expire overdue requests, tell the requester, repair stuck claims, process forgotten rows |
| Daily job | Delete requests closed more than 90 days ago, with tokens and pictures; delete rules whose folder is gone |
| Account deleted | Delete its requests, decision tokens and rules |
| Group deleted | Delete rules for that group |
| Feature switched off | Nothing can be sent or decided; expiry and deletion continue |

## Settings (`ConfigLexicon`, app `files_sharing`)

| Key | Type | Default | Effective when |
|---|---|---|---|
| `access_requests_enabled` | bool | true | Sharing is enabled |
| `access_requests_email_enabled` | bool | true | `sharebymail` provider, link sharing and share emails are on |
| `access_requests_federated_enabled` | bool | true | Outgoing federated sharing is on |
| `access_requests_rules_enabled` | bool | true | |
| `access_requests_expire_days` | int | 30 | Limited to 1–90 |
| `access_requests_lookup_exemptions` | array | `[]` | Names, `.suffixes`, CIDR ranges |

`AccessRequestConfig` is the only reader. Controllers, processor, decision service and rules all ask it (FR-049).
