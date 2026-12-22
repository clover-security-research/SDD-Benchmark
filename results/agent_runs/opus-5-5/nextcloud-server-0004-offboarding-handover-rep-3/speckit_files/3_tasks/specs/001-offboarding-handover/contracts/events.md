# Contract: Events, Notifications, Activity and Audit

## Typed events for other apps (FR-041)

Namespace `OCA\Offboarding\Event`. They are dispatched with `IEventDispatcher::dispatchTyped()` after the database change commits. Every event extends `OCP\EventDispatcher\Event` and implements `OCP\EventDispatcher\IWebhookCompatibleEvent` (so `webhook_listeners` can forward them).

| Event class | When | Getters |
|---|---|---|
| `PlanCreatedEvent` | plan inserted (manual or connector) | `getPlanId(): int`, `getLeaver(): IUser`, `getSuccessor(): IUser`, `getSource(): string`, `getConnectorId(): ?int` |
| `PlanUpdatedEvent` | successor, date, time or message changed | as above + `getPreviousSuccessorUid(): ?string`, `getChangedFields(): list<string>` |
| `PlanCancelledEvent` | plan cancelled | as `PlanCreatedEvent` |
| `CutoffStartedEvent` | a run claimed the plan (first run and retries) | as `PlanCreatedEvent` + `isRetry(): bool` |
| `CutoffCompletedEvent` | all steps done | as `PlanCreatedEvent` + `getReport(): array` (counts only) |
| `CutoffFailedEvent` | a step failed | as `PlanCreatedEvent` + `getStep(): string`, `getMessage(): string` |

`getWebhookSerializable()` returns `{planId, leaverUid, successorUid, source, connectorId, …event-specific scalars}`. It never contains personal-folder data or secrets.

Consumers inside the app: `NotificationService` (notifications + mail + activity), `AuditService`, `CallbackService` (connector plans), `PreviewService` (cancel or successor change → delete preview shares, clear the mount cache for the old successor via `IUserMountCache::removeMount` / mount cache invalidation).

## Events consumed

| Event | Listener | Purpose |
|---|---|---|
| `OCA\Settings\Events\BeforeTemplateRenderedEvent` | `AccountsPageListener` | add the `offboarding-accounts-action` script (research R-21) |
| `OCA\Files\Event\LoadAdditionalScriptsEvent` and `OCA\Files\Event\LoadSidebar` | `FilesScriptsListener` | personal action, notes tab, preview banner |
| `OCP\Files\Events\Node\NodeRenamedEvent` | `PersonalTraceListener` | path traces for personal folders (R-5) |
| `OCP\Files\Events\Node\BeforeNodeDeletedEvent` | `PersonalTraceListener` | file-ID traces for deletions inside personal folders |
| `OCP\Share\Events\BeforeShareCreatedEvent` | `PreviewShareGuardListener` | veto disallowed shares from the preview (R-6) |
| `OCP\Share\Events\ShareCreatedEvent` | `PreviewShareGuardListener` | record allowed preview shares |
| `OCP\User\Events\UserDeletedEvent` | `UserDeletedListener` | fail the leaver's plan. Cleanup when the successor is deleted |
| `OCP\SabrePluginAddEvent` | `DavPluginListener` | metric: first preview `PROPFIND` (R-20) |

## Notifications (app `offboarding`, `INotifier`)

| Subject | Recipient | Parameters (rich objects) | Actions |
|---|---|---|---|
| `plan_created_leaver` | leaver | plan, successor (user), date | open *My offboarding* |
| `named_successor` | successor | plan, leaver (user), date | open preview |
| `successor_removed` | former successor | leaver (user) | – |
| `plan_updated` | leaver, successor, creator (for HR updates of manual plans) | changed fields, actor or connector label | – |
| `plan_cancelled` | leaver, successor | actor or connector label | – |
| `personal_reminder` | leaver | date | open *My offboarding* |
| `cutoff_failed` | creator, offboarding admins | plan, step, message | open admin plan view |
| `report_ready` | creator (or offboarding admins for connector plans), successor | plan | open report, download PDF |
| `reshare_request` | sharer outside the leaver's groups | file (by share), successor | primary: *Re-share with successor* (`POST /reshare/{shareId}`) |
| `preview_share_removed` | successor | – (no names) | – |

Email is sent for `plan_created_leaver`, `named_successor`, `successor_removed`, `plan_updated`, `plan_cancelled`, `personal_reminder` and `report_ready` (FR-007, FR-017, FR-025), through `IMailer` templates in the recipient's language.

## Activity (FR-007)

App `offboarding`, type `offboarding`, with a setting in the activity settings (stream on, mail off by default). Subjects: `plan_created`, `plan_updated`, `plan_cancelled`, `named_successor`, `successor_removed`, `cutoff_completed`. Affected users: leaver and successor.

## Admin audit (FR-040)

Dispatched as `OCP\Log\Audit\CriticalActionPerformedEvent` with a message and parameters:

| Action | Message template | Parameters |
|---|---|---|
| plan created / updated / cancelled | `Offboarding plan %s for "%s" %s by %s` | planId, leaverUid, action, actor (`user:<uid>` or `connector:<id>`) |
| cutoff started | `Offboarding cutoff started for plan %s (retry: %s)` | planId, bool |
| step completed / failed | `Offboarding plan %s step %s %s` | planId, step, `completed`/`failed` |
| connector created / paused / resumed / deleted / secret rotated / state changed | `Offboarding connector %s %s by %s` | connectorId, action, actor |

Secrets, personal-folder names and paths, and note contents are never included.
