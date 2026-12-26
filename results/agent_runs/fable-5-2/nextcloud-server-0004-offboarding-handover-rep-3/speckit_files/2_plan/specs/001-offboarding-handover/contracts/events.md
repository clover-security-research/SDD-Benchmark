# Contract: Events for other apps

Typed events dispatched through `OCP\EventDispatcher\IEventDispatcher` (FR-040). Namespace `OCA\Offboarding\Events`. Listeners register with `IRegistrationContext::registerEventListener`.

| Event | Dispatched | Getters |
|---|---|---|
| `PlanCreatedEvent` | after a plan is stored | `getPlanId(): int`, `getLeaverId(): string`, `getSuccessorId(): string` |
| `PlanUpdatedEvent` | after successor, date or time changed | same, plus `getPreviousSuccessorId(): ?string` |
| `PlanCancelledEvent` | after cancellation (manual, HR, leaver deleted) | same as created |
| `CutoffStartedEvent` | after the run is claimed and step 1 is done | same as created |
| `CutoffCompletedEvent` | after step 8 | same as created |

Rules:

- Events are notifications; they cannot veto or change the plan.
- They carry identifiers only. No file names, no personal-folder information, no report content.
- A failing listener must not fail the cutoff: listener exceptions are logged and the run continues.

## Events the app consumes

| Event | Reaction |
|---|---|
| `OCP\User\Events\UserDeletedEvent` | leaver → open plan cancelled; successor → managers warned |
| `OCP\User\Events\UserChangedEvent` (`enabled`) | successor disabled → managers warned |
| `OCP\Share\Events\BeforeShareCreatedEvent` | preview-share and personal-folder rules (research R-15) |
| `OCP\Share\Events\ShareCreatedEvent`, `ShareDeletedEvent` | keep `offb_preview_shares` in sync |
| `OCP\Files\Events\Node\BeforeNodeDeletedEvent` | record deletions inside personal folders (research R-14) |
| `OCP\Group\Events\GroupDeletedEvent`, `UserDeletedEvent` | clean up rows that reference them |
| `OCA\Settings\Events\BeforeTemplateRenderedEvent` | load the account-list action script |
| `OCA\Files\Event\LoadAdditionalScriptsEvent`, `OCA\Files\Event\LoadSidebar` | load the Files integration |
