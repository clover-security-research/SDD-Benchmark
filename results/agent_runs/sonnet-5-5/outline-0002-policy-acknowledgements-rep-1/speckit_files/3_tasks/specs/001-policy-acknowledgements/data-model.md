# Data Model: Policy Acknowledgements

All tables use UUID primary keys and `createdAt`/`updatedAt`; `teamId` is on each for scoping.

## acknowledgement_requests
| Field | Type | Notes |
|-------|------|-------|
| id, teamId | UUID | |
| documentId | UUID FK documents | root document; partial unique index (`documentId`) WHERE `state='open'` (FR-002) |
| createdById | UUID FK users | owner at creation |
| audience | JSONB | `{ everyone: bool, userIds: [], groupIds: [] }` |
| includeNested | bool | policy pack |
| requireTypedName | bool | |
| message | text, nullable | max 2,000 chars |
| dueDate | DATE | must be future on create and update |
| timeZone | string | owner's zone at creation/update |
| round | int, default 1 | |
| state | enum open, closed, withdrawn | |
| secret | string | per-request link signing secret |
| closedAt, withdrawnAt | timestamp | nullable |

State transitions: open → closed (owner, auto 30 days after due, document archived/unpublished/deleted); open → withdrawn (owner/admin). Closed and withdrawn are terminal; Ask again is refused when not open.

## acknowledgement_members
| Field | Type | Notes |
|-------|------|-------|
| id, requestId, teamId | UUID | |
| userId | UUID FK users | unique (`requestId`,`userId`), so one row however added |
| source | enum individual, group, everyone | first route recorded; `groupIds` list is recomputed |
| addedAt, removedAt | timestamp | removed members without a response disappear from counts |
| grantedMembershipIds | UUID[] | access grants made by this request (withdraw removes only these) |

## acknowledgement_responses (immutable)
| Field | Type | Notes |
|-------|------|-------|
| id, requestId, teamId | UUID | |
| round | int | |
| documentId | UUID | no cascade; survives deletion |
| revisionId | UUID | latest revision at confirmation |
| userId | UUID | |
| method | enum app, email, in_person | |
| recordedById | UUID, nullable | set for in_person |
| typedName | string, nullable | |
| ipAddress (45), userAgent (512) | string | owners/admins only |
| briefingDate | DATE, nullable | in_person |
| acknowledgedAt | timestamp | |
| documentTitle, userName, userEmail | string | denormalised for evidence |

Unique (`requestId`,`round`,`documentId`,`userId`). No update or delete. Retention 7 years from `acknowledgedAt`.

## acknowledgement_reminders
| Field | Type | Notes |
|-------|------|-------|
| id, memberId, requestId | UUID | |
| round | int | |
| slot | string | `due-3d`, `due`, `week-N`, `initial`, `nudge` |
| sentOn | DATE | unique (`memberId`,`sentOn`) for daily cap; unique (`memberId`,`round`,`slot`) except `nudge` |

## Derived values
- **Status** (per member, current round): Confirmed (responses cover every covered document), Overdue (outstanding and past `dueDate`), Outstanding, Left the workspace (user suspended/deleted).
- **Progress**: confirmed / (members excluding left-without-response).
- Index additions: `acknowledgement_members(userId)` for To confirm; `acknowledgement_requests(teamId,state)`.

## Other changes
`TeamPreference.Acknowledgements`; `PlanFeature.Acknowledgements`; `NotificationEventType.AcknowledgementRequested`; `FileOperationFormat.AcknowledgementEvidence`; new `Event` names.
