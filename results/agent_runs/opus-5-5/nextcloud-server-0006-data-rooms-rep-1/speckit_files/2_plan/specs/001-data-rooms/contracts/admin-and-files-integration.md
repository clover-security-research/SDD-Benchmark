# Contract: Administration and Files integration

## Admin settings

- Page: Administration → *Data rooms* (`OCA\DataRooms\Settings\AdminSection`, `OCA\DataRooms\Settings\Admin implements IDelegatedSettings`).
- Endpoints (OCS, `/ocs/v2.php/apps/data_rooms/api/v1/admin/settings`):
  - `GET` — `#[AuthorizedAdminSetting(settings: Admin::class)]`
  - `PUT` — same attribute + `#[PasswordConfirmationRequired]`; body: `allowedGroups: string[]`, `watermarkTemplate: string`, `participantsPerGroup: int (1–1000)`, `maxGroupsPerRoom: int (1–500)`, `mailSenderName: string`, `webhooksAllowInternal: bool`.
  - Non-admin, non-delegated → `403` (US8-3).
- Every changed key dispatches `CriticalActionPerformedEvent('Data rooms setting "%s" changed', …)` (US8-2).

## Audit log messages (CriticalActionPerformedEvent)

Room created / deleted / opened / closed (manual or deadline) / reopened; ownership handed over; deal-team member added / removed / role changed; bidder group created / deleted; grant changed (group, folder path, level); participant invited / removed (with inviter); webhook URL changed (host only; secret never logged). Parameters include room id and actor; e-mail addresses are logged as-is like other admin_audit entries for shares by mail.

## Files app

- `LoadAdditionalScriptsEvent` listener loads `data_rooms-files` script and initial state `{ canCreateRooms: bool }`.
- File action `data-rooms-create` ("Turn into data room") on single folders with `Permission.SHARE`; hidden when `canCreateRooms` is false (UI only — the API re-checks, US1-4). If the folder already is a room for the caller, action "Open data room" is shown instead.
- No changes to `files_sharing` public pages, DAV, previews or link shares (FR-043).

## Capabilities

None exposed. Room existence must not be discoverable through capabilities.

## Setup checks

`OCA\DataRooms\SetupChecks\RenderingSupport` (`ISetupCheck`): warning when `imagick` is missing, lacks the PDF delegate, or no `IConversionManager` provider supports Office → PDF.
