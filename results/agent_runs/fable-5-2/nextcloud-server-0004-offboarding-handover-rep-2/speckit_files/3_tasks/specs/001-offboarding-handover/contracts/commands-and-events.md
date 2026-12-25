# Contract: command line, events for other apps, audit entries

## Server command line (FR-062)

Registered in `apps/offboarding/appinfo/info.xml`. All support `--output=json`.

| Command | Purpose |
|---|---|
| `occ offboarding:list [--status=<status>] [--leaver=<id>]` | Plans with ID, leaver, successor, cutoff time, status, current step, source |
| `occ offboarding:retry <plan-id>` | Continue a failed cutoff from the failed step. Exit code 0 on completion, 1 if a step failed again, 2 if the plan is not in status `failed`. |
| `occ offboarding:connectors` | Connectors with ID, name, product, state and event address. Never prints a secret. |

`occ files:transfer-ownership` keeps its options and behaviour (FR-067).

## Events for other apps (FR-065)

Namespace `OCA\Offboarding\Event`, dispatched through `IEventDispatcher`, usable by `webhook_listeners`.

| Event | When |
|---|---|
| `PlanCreatedEvent` | a plan was saved for the first time |
| `PlanUpdatedEvent` | successor, date, time or confirmation changed |
| `PlanCancelledEvent` | a plan was cancelled |
| `CutoffStartedEvent` | the plan went to `executing` |
| `CutoffCompletedEvent` | all steps completed |

Each offers `getPlanId()`, `getLeaver(): IUser`, `getSuccessor(): IUser`, `getStatus()`. No event exposes personal folder markings, notes or connector secrets.

## Audit entries (FR-063)

Written through `CriticalActionPerformedEvent`, so they appear in the audit log when `admin_audit` is enabled. Each names the actor (account ID, or `connector:<id>`), the plan or connector and, through the log itself, the time.

| Operation | Parameters |
|---|---|
| `offboarding.plan.created` / `.changed` / `.cancelled` / `.confirmed` | plan, leaver, successor, actor, changed fields |
| `offboarding.cutoff.started` | plan, leaver, successor |
| `offboarding.cutoff.step.completed` / `.failed` | plan, step, attempt, counts |
| `offboarding.roles.assigned` | plan, group IDs, actor |
| `offboarding.connector.created` / `.paused` / `.resumed` / `.deleted` / `.secret_rotated` / `.state_changed` | connector, actor |
| `offboarding.connector.event.applied` | connector, event row, actor |
| `offboarding.connector.event.rejected` | connector (if known), reason; never the content |

Personal folders appear only as a count and a total size. Secrets, signatures and event bodies are never written.

## Notifications and activity

| Recipient | Occasion | Channel |
|---|---|---|
| Leaver | plan created, changed, cancelled; reminder 3 days before cutoff | app and email; activity for created and changed |
| Leaver | immediate cutoff has run | email |
| Successor (new and previous) | named, replaced; cutoff completed with report | app; email for the report; activity for named and completed |
| Creator (if a person) | any change by someone else; cutoff held; report | app; email for the report |
| Offboarding and instance administrators | cutoff held; cutoff failed | app |
| Sharer of an item the leaver had received | passed on (*Undo*) or not passed on (*Re-share with successor*) | app |

Texts name the leaver, the successor and the date. They never name personal folders.
