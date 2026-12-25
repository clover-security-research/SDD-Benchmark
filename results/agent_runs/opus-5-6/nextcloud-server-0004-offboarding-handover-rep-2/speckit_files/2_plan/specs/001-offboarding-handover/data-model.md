# Data Model: Offboarding and Handover

**Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Tables are created by one migration in `apps/offboarding/lib/Migration`. Names exclude the `oc_` prefix. IDs are `BIGINT`, UIDs and GIDs `VARCHAR(64)`, times are UTC Unix seconds in `BIGINT`. Entities extend `Entity`, mappers `QBMapper`. JSON is stored as `TEXT`.

## Overview

```text
offboarding_plans 1──8 offboarding_steps
        │ 1──* offboarding_items        (per-share, per-role, per-offer, per-file outcomes)
        │ 1──* offboarding_marks        (personal folders)
        │ 1──* offboarding_deletions    (items deleted while the plan is open)
        │ 1──* offboarding_notes
        │ 1──* offboarding_helpers
        └ *──0..1 offboarding_connectors 1──* offboarding_destinations
                         │ 1──* offboarding_hr_events 1──* offboarding_callbacks
                         │ 1──* offboarding_samples
                         └ 1──* offboarding_matches
```

## offboarding_plans

| Field | Type | Notes |
|---|---|---|
| id | bigint | |
| leaver, successor | uid | |
| open_leaver | uid, null | equals `leaver` while open; **unique** |
| last_day | char(10) | `YYYY-MM-DD` |
| cutoff_time | char(5) | `HH:MM`, instance time |
| cutoff_at | bigint | UTC, derived; indexed with `status` |
| status | string(16) | see below |
| current_step | smallint, null | 1 to 8 |
| revision | int | increased by each change |
| claim_token, heartbeat_at | string / bigint, null | current runner |
| source | string(16) | `manual`, `hr` |
| connector_id | bigint, null | kept as label source; see `connector_label` |
| connector_label | string(255), null | product name, survives connector deletion |
| created_by | uid, null | null for HR |
| chooser_type, chooser_id | string | `user` or `connector`; who last chose the successor |
| admin_confirmed_by | uid, null | instance admin who made or confirmed the plan (FR-003) |
| message | text, null | at most 1000 characters |
| review_ends_at | bigint | saved time + review window |
| review_done_at | bigint, null | leaver finished review |
| preview_opened_at | bigint, null | first time open; audited |
| preview_first_visit_at | bigint, null | for aggregate figures only |
| preview_name | string(250) | folder name in the successor's Files |
| marks_revision | int | increased when marks change |
| target_folder_id, target_name | bigint / string, null | set in step 3 |
| files_moved | bool | successor is fixed once true |
| cancel_reason | string(64), null | |
| created_at, updated_at, completed_at | bigint | |

**Validation**

- The leaver exists, is not the requester, and is not the last enabled instance admin.
- The successor is enabled and is not the leaver.
- `last_day` is a real date. If the resulting `cutoff_at` is in the past or `last_day` is today or earlier, `confirmImmediate` is required and `cutoff_at` becomes now.
- Any change of successor, date or time by someone who is not an instance admin clears `admin_confirmed_by`.
- The message is returned only to the leaver and plan managers.

**Status**

```text
scheduled ──review done or window passed──▶ in_handover
    │                                            │
    └───────────────cutoff due───────────────────┤
                                                 ▼
                          ┌── retry ──────── executing ──▶ completed
                          ▼                      │
                        failed ◀──step failed────┘

scheduled | in_handover ──cancel──▶ cancelled
```

- Open: `scheduled`, `in_handover`, `executing`, `failed`. Closed: `completed`, `cancelled`.
- A change of successor or date does not restart the review window. A new successor gets access at once if the preview is already open.
- If the leaver is an instance admin and `admin_confirmed_by` is empty at cutoff, the plan stays in its state with warning `admin_confirmation_needed`. It is not executed until confirmed; an account that was not confirmed is not disabled.
- `failed` before step 3 has moved anything: an instance or offboarding admin may name another successor on retry. The person who does so becomes the chooser.
- The unusable-successor check happens at the start of step 3, so the leaver is locked out regardless.

## offboarding_steps

Unique (`plan_id`, `step`).

| Field | Notes |
|---|---|
| step | 1 `disable`, 2 `delete_personal`, 3 `transfer_files`, 4 `outgoing_shares`, 5 `incoming_shares`, 6 `roles`, 7 `out_of_office`, 8 `report` |
| state | `pending`, `running`, `done`, `done_with_exceptions`, `failed` |
| attempts, started_at, finished_at | |
| counts | JSON, numbers only |
| error_code | stable code shown to people; technical detail goes to the server log |

`done_with_exceptions` means every item was handled or listed with a reason. It lets the plan complete and is never shown as fully successful.

## offboarding_items

Per-item journal. Makes retries safe and feeds the report. Unique (`plan_id`, `kind`, `ref`).

| Field | Notes |
|---|---|
| kind | `file_move`, `outgoing_share`, `incoming_share`, `membership`, `group_admin`, `notice` |
| ref | file ID, full share ID, GID, or `<type>:<recipient>` for a notice |
| state | `pending`, `moving`, `done`, `dropped`, `not_continued`, `outstanding`, `offered`, `accepted`, `unavailable` |
| reason | stable code, for example `external_group`, `privileged_group`, `chooser_not_entitled`, `node_missing` |
| data | JSON: relative path, share type, recipient, permissions, flags `during_handover`, `policy_exception`, `expired` |
| resolved_by, resolved_at | one-click follow-ups |

- Items never refer to personal content: step 2 runs first and stores only a count and size.
- Names of incoming items are not returned to the successor.

## offboarding_marks

Unique (`plan_id`, `file_id`).

| Field | Notes |
|---|---|
| file_id | folder in the leaver's home storage |
| created_at | |

- The folder must be owned by the leaver, in their home storage, below `files`, and not the root or a mount.
- Nested marks are allowed; count and size use only the topmost ones.
- Paths are always looked up from the file cache and never stored.

## offboarding_deletions

Unique (`plan_id`, `file_id`).

| Field | Notes |
|---|---|
| file_id, parent_file_id | recorded when an item is moved to trash |
| deleted_at | |
| personal | personal when deleted, or tagged by a later mark |
| mark_file_id | null, or the mark that tagged it |
| before_plan | true for older trash items found while marking: purged at cutoff, never previewed |

Removing a mark clears the tags it set, unless another mark still applies.

## offboarding_notes

Unique (`plan_id`, `file_id`). Fields: `file_id`, `text` (plain text, at most 2000 characters), `updated_at`. Visible to the successor only if the folder is not personal and the preview is open, or after cutoff. If step 3 changes a file ID, the note is updated by its relative path. Notes in personal folders are deleted in step 2.

## offboarding_helpers

Unique (`plan_id`, `file_id`, `recipient_type`, `recipient`).

| Field | Notes |
|---|---|
| file_id | item in the preview |
| recipient_type, recipient | `user` or `group` |
| created_by | the successor at that time |
| mount_name | name in the recipient's Files |
| share_id | null until cutoff creates the real share |

Rows are deleted when the plan is cancelled, the successor changes, the item becomes personal or the successor revokes them. A mount exists only while the preview is open and the successor is enabled.

## offboarding_connectors

| Field | Notes |
|---|---|
| public_id | 32 random characters, unique; used in URLs |
| name, product | product: `successfactors`, `personio`, `workday`, `other` |
| mapping | JSON: target field to JSON path |
| secret | encrypted; never returned |
| state | `setup`, `live`, `paused` |
| resume_state | state before pausing |
| capture_until | null, or at most 24 hours ahead; only in `setup` |
| default_callback_url | null |
| created_by, created_at | |

```text
setup ──first valid signed event──▶ live
setup | live ──pause──▶ paused ──resume──▶ previous state
```

Deleting removes the secret, destinations, samples, matches, events and callbacks. Plans stay, with `connector_id` empty and `connector_label` kept.

## offboarding_destinations

Unique (`connector_id`, `scheme`, `host`, `port`). Fields also: `internal` (bool), `approved_by`, `approved_at`. `scheme` is `https`, `host` is lower-case ASCII without credentials, path or wildcard. `internal = true` can only be set by an instance admin.

## offboarding_hr_events

Unique (`connector_id`, `event_id`). Processed in order of `id`.

| Field | Notes |
|---|---|
| event_id | 1 to 128 characters from `A-Za-z0-9._:-` |
| type | `leaver.created`, `leaver.updated`, `leaver.cancelled` |
| employee_key | hash of the normalised employee reference, for ordering |
| payload | JSON; blanked once older than the last 500 of the connector |
| status | `received`, `processed`, `unmatched`, `held`, `dismissed` |
| reason | for example `email_not_verified`, `other_connector`, `too_late`, `no_plan`, `successor_unusable`, `admin_confirmation_needed`, `waiting_for_earlier_event` |
| plan_id | null until known |
| callback_url | null; as received, not trusted |
| received_at, processed_at | |

```text
received ──▶ processed
    ├──▶ unmatched ──resolve──▶ processed
    └──▶ held ───────resolve──▶ processed
unmatched | held ──dismiss──▶ dismissed
```

## offboarding_callbacks

| Field | Notes |
|---|---|
| event_id, plan_id | |
| body | JSON to send |
| state | `queued`, `delivered`, `failed`, `blocked`, `expired` |
| attempts, next_attempt_at, first_attempt_at | |
| last_attempt_at, last_http_status, last_response | response at most 2 KiB |

Sent in order for each plan. `blocked` returns to `queued` when its destination is approved. `queued` waits while the connector is paused.

## offboarding_samples

`connector_id`, `body` (at most 64 KiB), `received_at`. The latest 10 are kept and removed when capture ends through Live or deletion.

## offboarding_matches

Unique (`connector_id`, `address`). Fields: `uid`, `system_email`, `primary_email`, `confirmed_by`, `confirmed_at`. Used only while both stored addresses still equal the account's.

## Settings

`IAppConfig` keys, declared in a `ConfigLexicon`:

| Key | Default | Who |
|---|---|---|
| `team_leads_enabled` | `true` | instance and offboarding admins |
| `default_cutoff_time` | `18:00` | instance and offboarding admins |
| `out_of_office_template` | empty = translated default | instance and offboarding admins |
| `review_window_hours` | `48` (24 to 168) | instance admins |

`IDelegatedSettings::getAuthorizedAppConfig()` returns nothing. Otherwise a delegated group could write `review_window_hours` through the general configuration API.

## Retention

- `UserDeletedEvent` for the leaver: cancel an open plan with a reason, then delete the plan and everything attached.
- `UserDeletedEvent` for successor or creator: keep the plan; warn managers if open.
- `GroupDeletedEvent`: remove helpers for the group; mark its outstanding roles as unavailable.
- Cancelled plans: delete marks, deletions, notes and helpers at once.
- Completed plans: marks and deletions are gone after step 2; notes and items stay for the report.
