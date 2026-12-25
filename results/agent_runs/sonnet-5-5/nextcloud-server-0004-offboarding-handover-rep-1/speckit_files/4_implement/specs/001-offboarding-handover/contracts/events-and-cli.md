# Contract: PHP events, CLI, notifications, audit

## PHP events (`OCA\Offboarding\Event\*`, extend `OCP\EventDispatcher\Event`)
`PlanCreatedEvent`, `PlanUpdatedEvent`, `PlanCancelledEvent`, `CutoffStartedEvent`, `CutoffCompletedEvent`. Each exposes `getPlanId()`, `getLeaver(): IUser` and `getSuccessor(): IUser`. They carry no secrets or personal folder names (FR-059).

## CLI (registered in `info.xml`)
| Command | Behaviour |
|---|---|
| `occ offboarding:plans [--status=...] [--output=json]` | List plans |
| `occ offboarding:retry <planId>` | Resume a failed plan at its failed step; non-zero exit when the plan is not failed |
| `occ offboarding:connectors [--output=json]` | List connectors with state and event address (never the secret) |

## Notifications and activity
Notifier object types: `offboarding_plan` (leaver, successor), `offboarding_reminder` (three days before cutoff), `offboarding_failed` (creator, admins), `offboarding_attention`, `offboarding_report`, `offboarding_reshare` (with a primary action calling `POST /reshare/{token}`). Activity types for the leaver (creation and changes) and the successor (named, completed).

## Audit (admin_audit)
Entries: plan created, updated, cancelled (actor or connector), cutoff started, step completed or failed, connector created, paused, deleted, secret rotated, state changed. Messages never contain secrets or personal folder names.
