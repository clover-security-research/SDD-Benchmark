# Contract: Typed Events for Other Apps (FR-054)

Namespace `OCA\Offboarding\Event`. They are dispatched with `IEventDispatcher::dispatchTyped()` after the database change is committed.

```php
abstract class APlanEvent extends \OCP\EventDispatcher\Event {
	public function getPlanId(): int;
	public function getLeaverUid(): string;
	public function getSuccessorUid(): string;
}
```

| Event | When | Extra getters |
|---|---|---|
| `PlanCreatedEvent` | A new plan is saved (manual or HR) | `getSource(): string` (`manual`\|`connector`) |
| `PlanUpdatedEvent` | Successor, date, cutoff time or message changed | `getPreviousSuccessorUid(): ?string` (when changed) |
| `PlanCancelledEvent` | The plan is cancelled | — |
| `CutoffStartedEvent` | The first claim of a plan for cutoff (not on retry) | — |
| `CutoffCompletedEvent` | Step 8 finished and the status is `completed` | — |

Consumers inside this app:

- `Listener\MountCacheListener` refreshes the mounts of the successor and previous successor on `PlanCreated`/`PlanUpdated`/`PlanCancelled`/`CutoffStarted`.
- `Listener\CallbackEnqueueListener` queues HR callbacks for connector plans on every plan status change. It listens to all five events plus the internal `PlanStatusChangedEvent`, which also covers `failed` and `scheduled`.

Consumers outside this app: none in this repository. `admin_audit` receives the audit trail through `OCP\Log\Audit\CriticalActionPerformedEvent` and needs no changes.

## Events consumed by this app

| Event | Listener | Purpose |
|---|---|---|
| `OCP\Share\Events\BeforeShareCreatedEvent` | `PreviewShareGuardListener` | Enforces FR-017 on preview items and records preview shares |
| `OCP\Files\Events\Node\BeforeNodeDeletedEvent` | `PersonalTrashTrackerListener` | Records items deleted while marked personal (R8) |
| `OCA\Files_Trashbin\Events\MoveToTrashEvent` | `PersonalPurgeListener` | Bypasses the trash during step 2 |
| `OCP\User\Events\UserDeletedEvent` | `UserDeletedListener` | Cancels or reschedules plans and cleans up rows |
| `OCP\User\Events\UserChangedEvent` (`enabled`) | `SuccessorAvailabilityListener` | A successor who is disabled moves the plan to `scheduled` |
| `OCA\Files\Event\LoadAdditionalScriptsEvent` | `LoadFilesScriptsListener` | Files integration (file action, sidebar tab, deleted-files view) |
| `OCA\Settings\Events\BeforeTemplateRenderedEvent` | `LoadUsersPageScriptsListener` | *Start offboarding* action on the Users page |
