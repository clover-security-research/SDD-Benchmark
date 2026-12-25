# Contract: Commands, events and audit

## Commands

Run by server operators with full authority; audited with actor `cli`.

| Command | Result |
|---|---|
| `offboarding:list [--status=] [--leaver=] [--output=plain\|json\|json_pretty]` | ID, leaver, successor, cutoff, status, step, source |
| `offboarding:retry <planId> [--successor=<uid>]` | Queues the retry. Exit 0 queued, 1 not found or not `failed`, 2 invalid successor |
| `offboarding:connector:list [--output=...]` | ID, name, product, state, event address. Never the secret |

A plan for an instance admin still needs confirmation by an instance admin before retry.

## Events for other apps

In `OCA\Offboarding\Events`. All implement `IWebhookCompatibleEvent` and expose only `planId`, `leaverId`, `successorId`.

| Class | When |
|---|---|
| `PlanCreatedEvent` | saved |
| `PlanUpdatedEvent` | successor, date or time changed |
| `PlanCancelledEvent` | cancelled |
| `CutoffStartedEvent` | claimed, before step 1 |
| `CutoffCompletedEvent` | all steps done |

Sent after the database change. An exception in a listener is logged and does not stop cutoff.

## Audit

Sent as `CriticalActionPerformedEvent`. The actor is a user, `connector:<name>`, `cli` or `system`.

| Operation | Details |
|---|---|
| `offboarding.plan.created`, `.updated`, `.cancelled`, `.confirmed` | plan, leaver; old and new values |
| `offboarding.preview.opened` | plan, successor, reason |
| `offboarding.cutoff.started`, `.retried`, `.completed` | plan |
| `offboarding.step.completed`, `.failed` | plan, step, counts, error code |
| `offboarding.role.granted` | plan, group, kind, granted by |
| `offboarding.event.rejected`, `.held`, `.confirmed`, `.dismissed` | connector, event, reason |
| `offboarding.connector.created`, `.updated`, `.paused`, `.resumed`, `.deleted`, `.rotated`, `.activated` | connector |
| `offboarding.destination.approved`, `.removed` | connector, scheme, host, port, internal |

- Never logged: secrets, signatures, payloads, the message to the leaver, notes, or names and paths of personal folders.
- Rejected unsigned requests are summarised per connector and hour, so outsiders cannot flood the log.
- File moves and share changes made during cutoff also appear through the existing listeners. While personal folders are deleted, those listeners log IDs only and show `[redacted]` in place of paths (research R10).

## Notifications

| Recipient | Occasion | Mail |
|---|---|---|
| Leaver | created, date or successor changed, cancelled, 3 days before cutoff | yes |
| Successor, former successor | named, replaced, cancelled, preview open | yes |
| Managers | successor unavailable, plan taken over by HR or another manager | yes |
| Creator, offboarding admins | failed, needs confirmation, held or unmatched HR event | yes |
| Person who shared | re-share offer | no |
| Creator, successor | report ready (offboarding admins where FR-056 says so) | yes, link only |

Each is recorded per recipient after sending, so a retry does not repeat it.
