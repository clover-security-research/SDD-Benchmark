# Contract: Events, audit and command line

## PHP events

Namespace `OCA\Offboarding\Event`, all implement `OCP\EventDispatcher\IWebhookCompatibleEvent`.

| Event | When |
|---|---|
| `PlanCreatedEvent`, `PlanUpdatedEvent`, `PlanCancelledEvent` | after the change is stored |
| `CutoffStartedEvent` | plan claimed, before the account is disabled |
| `CutoffCompletedEvent` | after the report step |

Data: `planId`, `leaver`, `successor` (user ids). A listener that throws is logged and does not affect the plan.

## Audit operations

`CriticalActionPerformedEvent`; every entry has the plan or connector id and an actor (`user:<uid>`,
`connector:<id>`, `system`, `cli`).

- `offboarding.plan.created`, `.updated`, `.cancelled`, `.retried`
- `offboarding.cutoff.started`, `.step_finished`, `.step_failed`
- `offboarding.role.confirmed`, `.declined`
- `offboarding.connector.created`, `.updated`, `.paused`, `.resumed`, `.deleted`, `.secret_rotated`, `.state_changed`
- `offboarding.destination.approved`, `.removed`
- `offboarding.event.released`

Never contained: secrets, payloads, names or paths of Personal folders.

## Activity

| For | Entry |
|---|---|
| Leaver | plan created, changed, cancelled |
| Successor | named as successor, cutoff completed |

## Commands

| Command | Options | Output |
|---|---|---|
| `occ offboarding:list` | `--status`, `--output=plain\|json\|json_pretty` | id, leaver, successor, cutoff, status, failed step |
| `occ offboarding:retry <planId>` | – | queues the run; exit 1 if the plan is not failed |
| `occ offboarding:connector:list` | `--output` | id, name, product, state, paused, address; never the secret |
