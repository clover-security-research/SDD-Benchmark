# Contract: Events, Notifications, Activity, Audit, Metrics, UI Extension Points

**Spec**: FR-006, FR-007, FR-027, FR-032, FR-035, FR-036, FR-057…FR-060 | **Research**: R-12, R-17, R-18

## Typed events for other apps (FR-059)

Namespace `OCA\Offboarding\Event`. Every event extends `OCP\EventDispatcher\Event` and implements `OCP\EventDispatcher\IWebhookCompatibleEvent`, so `webhook_listeners` can relay it. Each one is dispatched via `IEventDispatcher::dispatchTyped()` **after** the DB transaction commits.

| Event | When | Payload (`getWebhookSerializable()`) |
|---|---|---|
| `PlanCreatedEvent` | new plan saved | `{planId, leaverUid, successorUid, cutoffAt, source}` |
| `PlanUpdatedEvent` | successor, date or cutoff changed | `{planId, leaverUid, successorUid, previousSuccessorUid?, cutoffAt}` |
| `PlanCancelledEvent` | cancelled, auto-cancelled or closed | `{planId, leaverUid, successorUid, reason: 'manual'\|'hr'\|'leaver_deleted'\|'closed'}` |
| `CutoffStartedEvent` | status → executing (first time only, not on retry) | `{planId, leaverUid, successorUid}` |
| `CutoffCompletedEvent` | status → completed | `{planId, leaverUid, successorUid, targetFolder}` |

Consumers inside the app:
- `AuditListener`: dispatches `CriticalActionPerformedEvent`.
- `ActivityListener`
- `NotificationListener`: notifications and email.
- `HrCallbackListener`: queues callbacks for connector plans.
- `PreviewShareCleanupListener`: on cancel or successor change.

Step-level and connector-level audit entries are emitted directly by the runner and `ConnectorService`.

## Audit log (FR-057)

Via `OCP\Log\Audit\CriticalActionPerformedEvent($logMessage, $params, obfuscate: false, $type)`. These are logged by `admin_audit` (no change to that app).

| `type` | Message (params) |
|---|---|
| `offboarding.plan.created` / `.updated` / `.cancelled` | `Offboarding plan %(planId)s for "%(leaver)s" %(action)s by %(actor)s` (`actor` = UID or `connector:<name>`) |
| `offboarding.cutoff.started` | plan, leaver |
| `offboarding.cutoff.step` | plan, step, outcome `completed\|failed`, reason |
| `offboarding.plan.retried` / `.closed` | plan, actor |
| `offboarding.connector.created` / `.paused` / `.resumed` / `.deleted` / `.secret_rotated` / `.state_changed` | connector ID, name, actor, from→to |
| `offboarding.hr_event.confirmed` / `.rejected` | connector, event ID, actor |

## Notifications (`INotifier` app `offboarding`) and emails

| Subject | Recipient | Email | Actions |
|---|---|---|---|
| `plan_created_leaver` | leaver | yes | open **My offboarding** |
| `plan_changed_leaver` | leaver | yes | – |
| `plan_cancelled` | leaver, successor | yes | – |
| `successor_named` | successor | yes | open preview folder |
| `successor_removed` | former successor | yes | – |
| `plan_source_changed` | original manual creator | yes | – |
| `personal_reminder` | leaver (3 days before; on creation if < 3 days) | yes | open **My offboarding** |
| `successor_unavailable` | creator, admins, offboarding admins | yes | open plan |
| `leaver_deleted` | creator | yes | – |
| `cutoff_failed` | creator, admins, offboarding admins | yes | open plan |
| `report_ready` | creator (user) + successor; for HR plans: successor + offboarding admins (instance admins if no offboarding admin group) | yes (summary + link to PDF) | download PDF |
| `reshare_request` | sharer of a non-groupmate incoming share | yes | **Re-share** (`POST /incoming/{id}/reshare`), **Dismiss** |
| `hr_needs_review` | instance admins | yes | open delivery log |

The notification object is `plan/<id>` (or `incoming/<id>`). A notification is marked processed when its plan or item is resolved.

## Activity (FR-058)

Provider `OCA\Offboarding\Activity\Provider`, app `offboarding`:

| Type | Affected user | Subjects |
|---|---|---|
| `offboarding_leaver` | leaver | `plan_created`, `plan_changed`, `plan_cancelled` |
| `offboarding_successor` | successor | `successor_named`, `successor_removed`, `cutoff_completed` |

## Metrics (FR-060)

`IMetricFamily` implementations, registered in `Application::register()` like `files_sharing`'s `SharesCountMetric`:

| Name | Type | Labels |
|---|---|---|
| `offboarding_plans_created` | counter | `source=manual\|hr`, `month=YYYY-MM` |
| `offboarding_days_to_cutoff_median` | gauge | – |
| `offboarding_cutoff_failures` | counter | `step=1..8` |
| `offboarding_preview_opened_ratio` | gauge | – |

## UI extension points (frontend)

| Extension point | Code | Context | Visible when |
|---|---|---|---|
| Account list action "Start offboarding" / "Edit offboarding" | `OCA.Settings.UserList.registerAction` (`src/settings-users-action.ts`) | Settings → Accounts | `GET /plans/candidates/{uid}` → `canOffboard` |
| Admin settings "Offboarding" | `Settings\Admin` (`IDelegatedSettings`) + `AdminSection` | Administration | admin or offboarding admin |
| Personal settings "My offboarding" | `Settings\Personal` + `PersonalSection` | Personal settings | open plan as leaver (successors see their incoming plans here too) |
| File action "Mark as personal" / "Unmark personal" | `registerFileAction` (`src/files-init.ts`) | Files app (authenticated), folders in own storage | leaver with an open, non-executing plan. Inert on public share pages (no current user / not own storage) |
| Sidebar tab "Handover note" | `registerSidebarTab` | Files app | leaver (edit) on own folders; successor (read) on preview or transferred folders with a note |
