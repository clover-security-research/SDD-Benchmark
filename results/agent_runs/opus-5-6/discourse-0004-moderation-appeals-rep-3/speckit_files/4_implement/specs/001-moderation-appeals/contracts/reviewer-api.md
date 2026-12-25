# Contract: Reviewer, Notice Team and Admin Endpoints

All require a normal signed-in session. Someone with no reviewer access to a case gets 404. An entitled person excluded by FR-041 may read it, but every write returns 403 with a translated reason. Writes are refused while impersonating, and with API keys.

| Endpoint | Purpose | Allowed | Response |
|---|---|---|---|
| `GET /review/appeals.json` | Queue. Params `status`, `decision_type`, `age` (`overdue`), `awaiting`, `page` | Teams for their cases; appeals group and admins for all | 200 list and counts |
| `GET /review/appeals/:reference.json` | Full case | Entitled reviewers, read-only if excluded | 200 |
| `POST /review/appeals/:reference/assignee` | Pick up | Eligible | 200; 409 if taken |
| `DELETE /review/appeals/:reference/assignee` | Release | Assignee, appeals group, admins | 204 |
| `PUT /review/appeals/:reference/assignee` | `{username}` or `{team}` | Appeals group and admins, unless excluded | 200; 422 if the target is excluded |
| `POST /review/appeals/:reference/messages` | `{kind: "team_reply" or "internal_note", raw, links[], file_ids[]}` | Eligible | 201; replies 409 once decided |
| `POST /review/appeals/:reference/preview` | `{raw, links[]}` | Eligible | 200 `{cooked, evidence[]}` |
| `POST /review/appeals/:reference/files` | Multipart upload | Eligible | 201 `{id, filename, filesize, url}` |
| `PUT /review/appeals/:reference/recommendation` | `{outcome, reason, modified_until?}` | Eligible category team, account restrictions only | 200 |
| `GET /review/appeals/:reference/outcome-plan` | `?outcome=&modified_until=` | May decide | 200, below |
| `POST /review/appeals/:reference/decision` | `{outcome, reason, modified_until?}` | May decide | 200; 409 `already_decided` with the first outcome |
| `POST /review/appeals/:reference/follow-up` | Confirm manual follow-up | Eligible | 200 |
| `POST /review/appeals/:reference/retry` | Retry a failed outcome | Admins, appeals group | 202 |
| `DELETE /review/appeals/:reference/parties/:id` | End a representative's access | Appeals group, admins | 204 |
| `DELETE /review/appeals/:reference/evidence/:id` | Remove a card or file | Admins | 204 |
| `GET /review/appeals/:reference/files/:id` | File | Entitled reviewers | Bytes |

The queue responds with `{appeals, more, counts: {active, overdue, awaiting}}`. `status` is `active` (not decided) unless given. The 409 `already_decided` carries the case in `extras.case`; other 409 types are `taken` and `closed`.

## Who may decide

| Decision type | Category team | Appeals group | Admin |
|---|---|---|---|
| Post decisions, "no action", other | Yes, if it currently moderates the category | Yes | Yes |
| Suspended, silenced, account deleted | Recommend only | Yes | Yes |

The exclusions in FR-041 override every cell.

## Outcome plan

```json
{ "available_outcomes": ["upheld", "overturned", "modified"],
  "changes": ["The suspension ends now."],
  "unchanged": ["A later silence, recorded in DSA-2027-000420, remains in force."],
  "manual_follow_up": false }
```

The plan and the decision use the same reversal class. `modified_until` must be in the future and before the current end date, checked again under lock.

## Reviewer payload additions

`decision_maker`, `exclusion_reason`, `permissions`, `assignee`, `team`, `recommendation`, `overdue`, `snapshot_complete`, `timeline`, `side_effects` (for example, other posts hidden by a new member's silence), and full `application` state. `notice.name` and `notice.email` are present only for admins and members of the notice team.

`decision` also has `time_limited`. `timeline` mixes messages and events, told apart by `type` (`message` or `event`). `permissions` holds `can_*` flags, one for each write.

Live updates: MessageBus channel `/appeals/review`, published with `user_ids` of entitled reviewers, data `{reference, event}` only.

## Notices

| Endpoint | Purpose | Allowed | Response |
|---|---|---|---|
| `PUT /dsa/notices/:id/close` | `{outcome: "no_action" or "action_taken"}` | Notice team and admins | 200 `{reference?}`; 409 if closed; 404 for everybody else who is signed in |

The topic view of a notice message includes `dsa_notice: {id, reference, outcome, case_reference}` for the notice team.

## Current user and admin

- `CurrentUserSerializer` adds `can_review_appeals` and `open_appeals_count`. Membership of the appeals group changes neither `can_review` nor access to `/review`. The `User` `Fields` type and type test change with it.
- `POST /export_csv/export_entity.json` with entity `appeal_register`: admins only, same columns as the register.
- `GET /admin/reports/appeals`: filed, percentage overturned, and median days to decision, by decision type.
- Problem checks: `appeals_available` (appeal email set, appeals off), `appeal_without_reviewer`, `appeal_outcome_failed`.
