# Contract: events, audit entries, notifications and activity

## Events other apps can listen to (FR-058)

Dispatched through `OCP\EventDispatcher\IEventDispatcher::dispatchTyped()`. All extend `OCP\EventDispatcher\Event` and live in `OCA\Offboarding\Events`.

| Class | When |
|---|---|
| `PlanCreatedEvent` | a plan was saved for the first time |
| `PlanUpdatedEvent` | successor, last working day, cutoff time or source changed |
| `PlanCancelledEvent` | a plan was cancelled |
| `CutoffStartedEvent` | a plan moved to `executing` for the first time |
| `CutoffCompletedEvent` | the last step succeeded |

Each offers `getPlanId(): int`, `getLeaverUid(): string`, `getSuccessorUid(): string`. `PlanUpdatedEvent` adds `getPreviousSuccessorUid(): ?string`.

The events are dispatched after the change is stored. They carry no file names and no personal-folder information.

## Audit log entries (FR-056)

Written by dispatching `OCP\Log\Audit\CriticalActionPerformedEvent`; `admin_audit` logs them. The actor is a UID, `connector:<id>` or `occ`.

| Entry | Parameters |
|---|---|
| plan created / updated / cancelled | plan ID, leaver, successor, actor, changed fields |
| cutoff started | plan ID, leaver, trigger (`schedule`, `immediate`, `retry`) |
| cutoff step completed / failed | plan ID, step, reason code on failure |
| pending roles completed | plan ID, actor, group IDs |
| HR event resolved / confirmed / applied | connector ID, event row ID, actor |
| connector created / paused / resumed / deleted / secret rotated / state changed | connector ID, actor, new state |

Never included: secrets, signatures, file names, folder names, personal-folder paths.

## Notifications

One notifier, `OCA\Offboarding\Notification\Notifier`. Emails are sent for the rows marked with a check.

| Subject | To | Email | Action |
|---|---|---|---|
| plan created or changed | leaver | ✓ | open **My offboarding** |
| named successor / replaced as successor | successor, former successor | | open the plan |
| plan cancelled | leaver, successor | ✓ (leaver) | |
| successor unavailable before cutoff | plan managers | | open the plan |
| account you named is now leaving | managers of plans where the new leaver is successor | | open the plan |
| download your personal folders (3 days before) | leaver | ✓ | open **My offboarding** |
| cutoff failed | offboarding admins, instance admins | | open the plan |
| handover report | plan creator, successor | ✓ | open report, download PDF |
| incoming share moved to successor | sharer | | *Withdraw* |
| re-share with successor | sharer | | *Re-share with successor* |
| roles waiting for an administrator | offboarding admins, instance admins | | open the plan |
| HR event needs attention | offboarding admins (instance admins for held events) | | open delivery log |

Notification actions call the OCS endpoints in [ocs-api.md](./ocs-api.md); the endpoint re-checks the caller's permission.

## Activity (FR-057)

One activity setting and provider, declared in `info.xml`.

| Entry | For |
|---|---|
| offboarding plan created | leaver |
| offboarding plan changed | leaver |
| named as successor | successor |
| cutoff completed | successor |
