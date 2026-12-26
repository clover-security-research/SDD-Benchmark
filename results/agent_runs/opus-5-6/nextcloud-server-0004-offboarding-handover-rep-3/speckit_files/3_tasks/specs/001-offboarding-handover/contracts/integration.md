# Contract: Files, events, commands and audit

## Files and WebDAV

| Path in the account's Files | Who | Content |
|---|---|---|
| `Handover from <name>/` | Successor | `README.md` until the preview opens, then the leaver's files |
| `Handover from <name>/Recently deleted/` | Successor | Items deleted since plan creation |
| `<item name>/` or file | Colleague | One item shared from the preview |
| `Handover from <name> (<YYYY-MM-DD>)/` | Successor after cutoff | Transferred files |

Names get a numeric suffix if taken. In previews every write method (`PUT`, `DELETE`, `MOVE`, `COPY` into, `MKCOL`, `PROPPATCH` of content, version restore) is refused. Personal items return `404` as if they did not exist.

Read-only DAV property on folders: `{http://nextcloud.org/ns}handover-note`, returned only to the leaver and the current successor.

## PHP events

Namespace `OCA\Offboarding\Event`. All implement `IWebhookCompatibleEvent`.

| Class | When |
|---|---|
| `PlanCreatedEvent` | After a plan is saved |
| `PlanUpdatedEvent` | After successor, date or time changed |
| `PlanCancelledEvent` | After cancellation, including by account deletion |
| `CutoffStartedEvent` | After the plan is claimed, before step 1 |
| `CutoffCompletedEvent` | After step 9 |

Getters and webhook data: `planId`, `leaverId`, `successorId`. Listener errors are logged and do not stop a run.

## Commands

| Command | Options | Purpose |
|---|---|---|
| `offboarding:list` | `--status`, `--output` | List plans |
| `offboarding:retry <plan>` | | Retry a failed plan in this process |
| `offboarding:connector:list` | `--output` | List connectors without secrets |

Exit code 0 on success, 1 on failure. Output never contains personal folder names.

## Notifications

| Recipient | Occasion | Email |
|---|---|---|
| Leaver | Plan created, changed, cancelled; reminder to download personal folders | Yes; reminder in-app and email |
| Successor | Named, replaced, plan cancelled, report ready | Yes |
| Creator | Report ready, run failed | Yes |
| Offboarding admins | Run failed, event needs attention, groups withheld | In-app |
| Sharers | Items shared with the leaver, combined per sharer | In-app |

## Audit

`CriticalActionPerformedEvent` with these action names, each with the actor (account, connector or system):

`offboarding.plan.created`, `.updated`, `.successor_set`, `.cancelled`, `.preview_opened`, `.step`, `.retried`, `.completed`, `.failed`; `offboarding.group.withheld`, `.granted`; `offboarding.personal.marked`, `.unmarked` (no name or ID of the folder); `offboarding.event.confirmed`, `.dismissed`; `offboarding.connector.created`, `.updated`, `.state_changed`, `.rotated`, `.deleted`, `.destination_added`, `.destination_approved`, `.destination_removed`.
